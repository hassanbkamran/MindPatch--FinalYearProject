"""
MindPatch Desktop Monitoring Agent — Windows Native

Runs as a background daemon on Windows. Captures keyboard, mouse, and window
focus events, aggregates them into feature windows, and posts to the MindPatch
Flask classifier and Rails dashboard.

Usage (Windows PowerShell or double-click start_agent.bat):
    pip install -r requirements.txt
    python agent.py

Environment variables (all optional — defaults shown):
    FLASK_URL            http://localhost:5001
    RAILS_URL            http://localhost:3000
    AGENT_API_TOKEN      mindpatch-agent
    CONFIDENCE_THRESHOLD 0.75
    WINDOW_SECONDS       30

Model cognitive load mapping (from training data):
    Normal  — fast typing ~55 WPM, low backspaces ~6%, fast key rhythm ~180ms IKI
    Elevated — slower typing ~48 WPM, more errors ~11% backspace, slower rhythm ~210ms IKI
    Overload — slowest ~38 WPM, most errors ~19% backspace, slowest rhythm ~260ms IKI
"""

import ctypes
import logging
import os
import sys
import threading
import time
from collections import deque
from datetime import datetime

import psutil
import requests
from pynput import keyboard, mouse

# ── Configuration ─────────────────────────────────────────────────────────────

FLASK_URL            = os.environ.get("FLASK_URL",            "http://localhost:5001")
RAILS_URL            = os.environ.get("RAILS_URL",            "http://localhost:3000")
AGENT_TOKEN          = os.environ.get("AGENT_API_TOKEN",      "mindpatch-agent")
CONFIDENCE_THRESHOLD = float(os.environ.get("CONFIDENCE_THRESHOLD", "0.75"))
WINDOW_SECONDS       = int(os.environ.get("WINDOW_SECONDS",   "30"))
IDLE_THRESHOLD_S     = 120   # 2+ min with no input = break

IDE_PROCS = {
    "code.exe", "pycharm64.exe", "idea64.exe", "vim", "nvim",
    "sublime_text.exe", "atom.exe", "webstorm64.exe", "clion64.exe",
}
COMM_PROCS = {
    "slack.exe", "teams.exe", "outlook.exe", "discord.exe",
    "thunderbird.exe", "zoom.exe",
}

LOG_FILE = os.path.join(os.path.dirname(__file__), "log.txt")

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
    ],
)
log = logging.getLogger("mindpatch-agent")

# Separate file handler for the 1-second live metrics log (avoids mixing with aggregation logs)
_metrics_log = logging.getLogger("mindpatch-metrics")
_metrics_log.setLevel(logging.DEBUG)
_metrics_log.propagate = False
_mh_stream = logging.StreamHandler()
_mh_file   = logging.FileHandler(LOG_FILE, encoding="utf-8")
_mfmt = logging.Formatter("[%(asctime)s] LIVE %(message)s", datefmt="%H:%M:%S")
_mh_stream.setFormatter(_mfmt)
_mh_file.setFormatter(_mfmt)
_metrics_log.addHandler(_mh_stream)
_metrics_log.addHandler(_mh_file)

# ── Shared state (mutated by listener threads, read by aggregation loop) ──────

_lock = threading.Lock()

# Keyboard — window-level (reset every WINDOW_SECONDS)
_key_timestamps: list = []
_backspace_count = 0
_total_key_count = 0

# Mouse — window-level
_mouse_positions: deque = deque(maxlen=600)   # (time, x, y)
_scroll_events = 0

# Window focus — window-level (for IDE ratio in current window)
_focus_log: list = []          # [(start_time_epoch, process_name), ...]
_current_proc = ""

# Switch counts — session-level (NEVER reset, used for hourly rate over full session)
# This avoids the 30s-extrapolation bug (1 switch in 30s ≠ 120/h in practice).
_session_window_changes = 0    # total app switches since agent start
_session_comm_switches = 0     # total comm-tool switches since agent start

# Idle / break tracking
_last_activity_time = time.time()
_last_break_end = time.time()

# Agent start time (for session_duration_minutes)
_agent_start = time.time()


# ── Windows active-window helper ──────────────────────────────────────────────

def _get_active_process() -> str:
    try:
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        pid = ctypes.c_ulong()
        ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return psutil.Process(pid.value).name().lower()
    except Exception:
        return ""


# ── pynput keyboard listener ──────────────────────────────────────────────────

def _on_key_press(key):
    global _backspace_count, _total_key_count, _last_activity_time
    now = time.time()
    with _lock:
        _key_timestamps.append(now)
        _total_key_count += 1
        if key == keyboard.Key.backspace:
            _backspace_count += 1
        _last_activity_time = now


# ── pynput mouse listeners ────────────────────────────────────────────────────

def _on_mouse_move(x, y):
    global _last_activity_time
    now = time.time()
    with _lock:
        _mouse_positions.append((now, x, y))
        _last_activity_time = now


def _on_scroll(x, y, dx, dy):
    global _scroll_events, _last_activity_time
    with _lock:
        _scroll_events += 1
        _last_activity_time = time.time()


# ── Window focus polling thread (1 Hz) ───────────────────────────────────────

def _focus_polling_loop():
    global _current_proc, _session_window_changes, _session_comm_switches
    while True:
        proc = _get_active_process()
        now = time.time()
        with _lock:
            if proc != _current_proc:
                _focus_log.append((now, proc))
                _session_window_changes += 1
                if proc in COMM_PROCS:
                    _session_comm_switches += 1
                _current_proc = proc
        time.sleep(1)


# ── Feature computation ───────────────────────────────────────────────────────

def _compute_features() -> dict:
    now = datetime.now()
    with _lock:
        n_keys       = _total_key_count
        n_back       = _backspace_count
        kts          = list(_key_timestamps)
        positions    = list(_mouse_positions)
        n_scroll     = _scroll_events
        focus_log    = list(_focus_log)
        sess_switches = _session_window_changes   # cumulative session total
        sess_comm     = _session_comm_switches    # cumulative session total
        last_break   = _last_break_end

    now_epoch    = now.timestamp()
    elapsed_min  = WINDOW_SECONDS / 60.0          # used for scroll rate only
    session_min  = max((now_epoch - _agent_start) / 60.0, 1.0)   # never divide by 0

    # ── Typing features ────────────────────────────────────────────────────────
    # Use actual time from first keypress → now, NOT the fixed window length.
    # Rationale: if the user starts typing frantically at second 20 of a 30s window,
    # dividing by 0.5 min (30s) gives 24 WPM instead of the real 72 WPM — it takes
    # another full window before the label reflects the actual behaviour.
    if kts:
        typing_elapsed_min = max((now_epoch - kts[0]) / 60.0, 1 / 60.0)
        typing_rate_wpm    = (n_keys / 5.0) / typing_elapsed_min
    else:
        typing_rate_wpm    = 0.0
    backspace_ratio = (n_back / n_keys) if n_keys > 0 else 0.0

    if len(kts) >= 2:
        gaps = [kts[i + 1] - kts[i] for i in range(len(kts) - 1)]
        inter_key_interval_ms = (sum(gaps) / len(gaps)) * 1000.0
    else:
        # No keypresses this window — use a slow IKI (idle / low-engagement default)
        inter_key_interval_ms = 400.0

    # ── Switch rates (measured over full session, not just this 30s window) ────
    # Rationale: 1 switch in 30s would extrapolate to 120/h — far outside the
    # model's training range (max 80/h). Using the full session elapsed time gives
    # stable estimates that match the synthetic training distribution.
    app_switches_per_hour     = (sess_switches / session_min) * 60.0
    context_switches_per_hour = (sess_comm     / session_min) * 60.0

    # ── IDE focus ratio (measured in current window for recency) ───────────────
    if focus_log:
        ide_seconds = 0.0
        for i, (t_start, proc) in enumerate(focus_log):
            t_end = focus_log[i + 1][0] if i + 1 < len(focus_log) else now_epoch
            if proc in IDE_PROCS:
                ide_seconds += t_end - t_start
        ide_focus_ratio = min(ide_seconds / WINDOW_SECONDS, 1.0)
    else:
        ide_focus_ratio = 0.0

    # ── Mouse (measured in current window) ────────────────────────────────────
    if len(positions) >= 2:
        speeds = []
        for i in range(1, len(positions)):
            t1, x1, y1 = positions[i - 1]
            t2, x2, y2 = positions[i]
            dt = t2 - t1
            if dt > 0:
                dist = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
                speeds.append(dist / dt)
        mouse_velocity_norm = min((sum(speeds) / len(speeds)) / 2000.0, 1.0) if speeds else 0.0
    else:
        mouse_velocity_norm = 0.0

    scroll_speed_norm = min((n_scroll / elapsed_min) / 60.0, 1.0)

    # ── Session / time features ────────────────────────────────────────────────
    session_duration_minutes  = (now_epoch - _agent_start) / 60.0
    time_since_break_minutes  = (now_epoch - last_break)   / 60.0

    return {
        "typing_rate_wpm":          round(typing_rate_wpm, 2),
        "backspace_ratio":          round(backspace_ratio, 4),
        "inter_key_interval_ms":    round(inter_key_interval_ms, 2),
        "app_switches_per_hour":    round(app_switches_per_hour, 2),
        "ide_focus_ratio":          round(ide_focus_ratio, 4),
        "session_duration_minutes": round(session_duration_minutes, 2),
        "context_switches_per_hour":round(context_switches_per_hour, 2),
        "calendar_meetings_today":  0,
        "time_since_break_minutes": round(time_since_break_minutes, 2),
        "hour_of_day":              now.hour,
        "day_of_week":              now.weekday(),
        "scroll_speed_norm":        round(scroll_speed_norm, 4),
        "mouse_velocity_norm":      round(mouse_velocity_norm, 4),
        "notification_dismissals":  0,
    }


# ── Reset window counters ─────────────────────────────────────────────────────

def _reset_counters():
    global _key_timestamps, _backspace_count, _total_key_count
    global _mouse_positions, _scroll_events
    global _focus_log, _last_break_end
    # NOTE: _session_window_changes and _session_comm_switches are NEVER reset —
    # they accumulate across windows to give stable hourly rate estimates.
    with _lock:
        if time.time() - _last_activity_time >= IDLE_THRESHOLD_S:
            _last_break_end = time.time()
        _key_timestamps  = []
        _backspace_count = 0
        _total_key_count = 0
        _mouse_positions = deque(maxlen=600)
        _scroll_events   = 0
        _focus_log       = []


# ── Live metrics thread (prints + logs every second) ─────────────────────────

def _live_metrics_loop():
    """Prints current raw counters every second so you can verify capture is working."""
    _metrics_log.info("Live metrics started — updating every 1 second")
    while True:
        time.sleep(1)
        with _lock:
            keys      = _total_key_count
            backspace = _backspace_count
            kts       = list(_key_timestamps)
            n_mouse   = len(_mouse_positions)
            n_scroll  = _scroll_events
            proc      = _current_proc
            sess_sw   = _session_window_changes
            last_act  = _last_activity_time

        # Instant WPM: use actual time from first keypress in window, same logic as _compute_features
        if kts:
            typing_elapsed_min = max((time.time() - kts[0]) / 60.0, 1 / 60.0)
            instant_wpm = (keys / 5.0) / typing_elapsed_min
        else:
            instant_wpm = 0.0

        # Average IKI from this window's keypresses
        if len(kts) >= 2:
            gaps = [kts[i + 1] - kts[i] for i in range(len(kts) - 1)]
            avg_iki_ms = (sum(gaps) / len(gaps)) * 1000.0
        else:
            avg_iki_ms = 0.0

        back_ratio = (backspace / keys) if keys > 0 else 0.0
        idle_s     = time.time() - last_act

        _metrics_log.info(
            f"keys={keys:4d}  wpm≈{instant_wpm:5.1f}  backspace={back_ratio:.2f}({backspace})  "
            f"iki≈{avg_iki_ms:5.0f}ms  mouse_pts={n_mouse:3d}  scrolls={n_scroll:3d}  "
            f"app_sw(session)={sess_sw:3d}  active_proc={proc or '(none)':20s}  "
            f"idle={idle_s:4.0f}s"
        )


# ── OS notification ───────────────────────────────────────────────────────────

def _fire_notification(result: dict):
    try:
        from plyer import notification as plyer_notif
        plyer_notif.notify(
            title="MindPatch — Cognitive Load Alert",
            message=(
                f"{result['label_name']} detected. "
                "Open MindPatch for your micro-recovery."
            ),
            app_name="MindPatch",
            timeout=10,
        )
    except Exception as e:
        log.warning(f"Notification failed: {e}")


# ── Store event in Rails ──────────────────────────────────────────────────────

def _store_event(features: dict, result: dict):
    try:
        payload = {"features": features, **result}
        resp = requests.post(
            f"{RAILS_URL}/api/agent/prediction",
            json=payload,
            headers={"X-Agent-Token": AGENT_TOKEN},
            timeout=5,
        )
        if resp.status_code == 200:
            log.info(f"Stored event #{resp.json().get('event_id')} in Rails")
        else:
            log.warning(f"Rails returned {resp.status_code}: {resp.text[:200]}")
    except requests.exceptions.ConnectionError:
        log.warning(f"Could not reach Rails at {RAILS_URL}")
    except Exception as e:
        log.warning(f"Rails store error: {e}")


# ── Main aggregation loop ─────────────────────────────────────────────────────

def _aggregation_loop():
    log.info(
        f"Aggregation loop started — window={WINDOW_SECONDS}s  "
        f"Flask={FLASK_URL}  Rails={RAILS_URL}"
    )
    while True:
        time.sleep(WINDOW_SECONDS)

        features = _compute_features()
        log.info(
            f"Window: wpm={features['typing_rate_wpm']:.1f}  "
            f"backspace={features['backspace_ratio']:.2f}  "
            f"iki={features['inter_key_interval_ms']:.0f}ms  "
            f"app_sw/h={features['app_switches_per_hour']:.1f}  "
            f"ide={features['ide_focus_ratio']:.2f}  "
            f"break={features['time_since_break_minutes']:.1f}min"
        )

        try:
            resp   = requests.post(f"{FLASK_URL}/predict", json=features, timeout=10)
            result = resp.json()

            if resp.status_code != 200 or "error" in result:
                log.error(f"Flask error ({resp.status_code}): {result.get('error', result)}")
            else:
                log.info(
                    f"Prediction: {result['label_name']}  "
                    f"confidence={result['confidence']:.2f}"
                )
                _store_event(features, result)

                if result["label_id"] >= 1 and result["confidence"] >= CONFIDENCE_THRESHOLD:
                    log.info("Firing OS notification")
                    _fire_notification(result)

        except requests.exceptions.ConnectionError:
            log.warning(f"Flask not reachable at {FLASK_URL} — skipping prediction")
        except Exception as e:
            log.error(f"Prediction error: {e}")

        _reset_counters()


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if sys.platform != "win32":
        log.warning(
            "This agent targets Windows. Window-focus and notification features "
            "require win32 APIs and will be skipped on other platforms."
        )

    # Window-focus polling thread (daemon — exits when main thread exits)
    threading.Thread(target=_focus_polling_loop, daemon=True).start()

    # Live metrics thread — prints raw counters every second to terminal + log.txt
    threading.Thread(target=_live_metrics_loop, daemon=True).start()

    # pynput listeners (daemon threads internally)
    kb_listener = keyboard.Listener(on_press=_on_key_press)
    kb_listener.start()

    ms_listener = mouse.Listener(on_move=_on_mouse_move, on_scroll=_on_scroll)
    ms_listener.start()

    log.info("MindPatch Monitoring Agent started. Press Ctrl+C to stop.")

    try:
        _aggregation_loop()
    except KeyboardInterrupt:
        log.info("Agent stopped by user.")
        kb_listener.stop()
        ms_listener.stop()
