# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What is MindPatch?

MindPatch is an **Adaptive Cognitive Micro-Recovery System** built as a Final Year Project (FYP). It monitors software developers' cognitive load in real time by analysing behavioural signals (typing rate, app switches, IDE focus, etc.) and automatically delivers short micro-recovery interventions (breathing exercises, posture resets, meditation prompts) when overload is detected.

The system classifies cognitive state into three levels: **Normal (0)**, **Elevated (1)**, **Overload (2)**.

---

## System Architecture

MindPatch is composed of two independently-running services that communicate over HTTP:

```
Browser  ──►  Rails App (port 3000)  ──►  ML Flask Service (port 5001)
                    │                              │
              SQLite3 (db/)              ml_pipeline/models/*.pkl
```

**Rails App** (`app/`, `config/`, `db/`): handles the web UI, user sessions, storing cognitive events, interventions, EMA responses, and SUS surveys. It is a standard Rails 8.1 MVC app with Hotwire (Turbo + Stimulus) and TailwindCSS. Uses Propshaft for assets, Importmap for JS, Solid Cache + Solid Queue for caching/background jobs.

**ML Flask Service** (`ml_service/app.py`): a thin Flask REST API that loads the trained model from `ml_pipeline/models/` and exposes `POST /predict`, `POST /predict/batch`, `GET /health`, and `GET /model/info`.

**ML Pipeline** (`ml_pipeline/`): Python training code. `run_pipeline.py` orchestrates: data generation → training → evaluation → smoke test. Artefacts are written to `ml_pipeline/models/`. The primary model is a Random Forest; if weighted F1 < 0.80 it falls back to GradientBoosting/XGBoost.

### How a prediction flows

1. The monitoring page (`/monitoring`) auto-fires `POST /predictions` every 30 seconds via JavaScript.
2. `PredictionsController#create` calls `MlService.predict(features_hash)` — a 3-second-timeout HTTP call to the Flask service.
3. The Flask service calls `predict()` from `ml_pipeline/src/predict.py`, which derives `workload_index` and `fatigue_score` from the raw inputs, scales them, and runs the model.
4. The Rails controller persists a `CognitiveEvent`, optionally samples an `Intervention` from the DB, and returns JSON to the browser.
5. If `label_id >= 1`, the JS overlay shows the intervention with a countdown timer.

### Authentication model

There is **no password authentication**. This is a single-user MVP. `ApplicationController#set_current_user` auto-assigns `User.first` to the session on first visit. All protected routes use `before_action :require_login` which redirects to profile creation if no user exists.

---

## Running the Project

### Quick start (all services)

```bash
bash start.sh
```

This trains the model if not already trained, starts the Flask ML service on `:5001`, then starts Rails on `:3000`.

### Manual startup

**1. Train the ML model** (first time only, ~1–2 min):
```bash
cd ml_pipeline
pip install -r requirements.txt
python3 run_pipeline.py
# skip evaluation plots:
python3 run_pipeline.py --skip-eval
```
Artefacts written to `ml_pipeline/models/`.

**2. Start the ML service** (keep running in a separate terminal):
```bash
cd ml_service
python3 app.py
# Listens on http://localhost:5001
```

**3. Start the Rails app**:
```bash
bin/dev            # starts Rails + TailwindCSS watcher (Procfile.dev)
# or
bundle exec rails server -p 3000
```

**4. Set up the database** (first time):
```bash
bundle exec rails db:create db:migrate db:seed
```
`db:seed` populates the 12 default micro-recovery interventions.

### Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `ML_SERVICE_URL` | `http://localhost:5001` | Base URL for the Flask ML service |
| `RAILS_MASTER_KEY` | — | Required in production for credentials |

---

## Starting the App

### Prerequisites (one-time system setup on WSL2 / Ubuntu)

**Python virtual environment**
```bash
cd /mnt/d/Code_Projects/MindPatch---FYP
python3 -m venv .venv
source .venv/bin/activate
pip install -r ml_pipeline/requirements.txt
```

> `ml_pipeline/requirements.txt` must have `seaborn==0.13.2` (not `1.0.0` — that version does not exist and will cause pip to fail).

**Ruby 3.3.4 via rbenv**
```bash
# Install rbenv + ruby-build
curl -fsSL https://github.com/rbenv/rbenv-installer/raw/HEAD/bin/rbenv-installer | bash

# Add to shell
echo 'export PATH="$HOME/.rbenv/bin:$PATH"' >> ~/.bashrc
echo 'eval "$(rbenv init - bash)"' >> ~/.bashrc
source ~/.bashrc

# Install build dependencies
sudo apt-get install -y build-essential libssl-dev libreadline-dev zlib1g-dev \
  libsqlite3-dev libyaml-dev libffi-dev

# Install Ruby (takes 5–10 min to compile)
rbenv install 3.3.4
rbenv global 3.3.4

# Install Bundler and gems (run from the project root)
gem install bundler
cd /mnt/d/Code_Projects/MindPatch---FYP
bundle install
```

**Database setup (first time only)**
```bash
bundle exec rails db:create db:migrate db:seed
```
`db:seed` loads the 12 built-in micro-recovery interventions. Without it the intervention overlay will never show content.

---

### First time start

```bash
cd /mnt/d/Code_Projects/MindPatch---FYP
source .venv/bin/activate        # activate Python env
bash start.sh
```

`start.sh` will train the ML model on first run (~1–2 min), then start the Flask ML service on `:5001` and Rails on `:3000`. Open `http://localhost:3000` in the browser after the green "MindPatch is running!" box appears and Puma prints `Listening on`.

---

### Every subsequent start

```bash
cd /mnt/d/Code_Projects/MindPatch---FYP
source .venv/bin/activate        # must be active or Flask will fail with ModuleNotFoundError
bash start.sh
```

---

### If a port is already in use (common after a crashed session)

```bash
fuser -k 5001/tcp    # kills leftover Flask process
fuser -k 3000/tcp    # kills leftover Rails/Puma process
bash start.sh
```

If `fuser` does not work:
```bash
lsof -i :5001        # find the PID
kill -9 <PID>
```

---

### If the browser shows "connection refused" on localhost:3000 (WSL2)

Rails binds to `0.0.0.0` via the `-b` flag already set in `start.sh`. If you still cannot connect, verify Puma printed `Listening on http://0.0.0.0:3000` (not `127.0.0.1` only). If it shows `127.0.0.1`, the `start.sh` change may not have saved — check line 61 of `start.sh`:

```bash
bundle exec rails server -b 0.0.0.0 -p 3000 &
```

---

## Key Domain Models

| Model | Table | Key relationships |
|---|---|---|
| `User` | `users` | has_many :work_sessions, :ema_responses, :sus_responses |
| `WorkSession` | `work_sessions` | belongs_to :user; has_many :cognitive_events, :ema_responses |
| `CognitiveEvent` | `cognitive_events` | belongs_to :work_session; label_id 0/1/2 |
| `Intervention` | `interventions` | standalone; categories: breathing, posture, meditation, focus_music, mindfulness |
| `EmaResponse` | `ema_responses` | Ecological Momentary Assessment (self-reported stress/focus/fatigue/productivity) |
| `SusResponse` | `sus_responses` | System Usability Scale — 10-question survey, calculated `total_score` |

`WorkSession#status` is one of `active | paused | completed`. Only one session is "active" at a time. `User#active_session` returns it.

---

## ML Feature Set

The 14 raw input features sent from the browser to `POST /predictions`:

- `typing_rate_wpm`, `backspace_ratio`, `inter_key_interval_ms`
- `app_switches_per_hour`, `ide_focus_ratio`, `session_duration_minutes`
- `context_switches_per_hour`, `calendar_meetings_today`, `time_since_break_minutes`
- `hour_of_day`, `day_of_week`, `scroll_speed_norm`, `mouse_velocity_norm`, `notification_dismissals`

Two derived features (`workload_index`, `fatigue_score`) are computed in `ml_pipeline/src/predict.py#_derive_features` before the model runs. The scaler and model are module-level singletons loaded once per Flask process.

### Deterministic Classifier Thresholds

Classification is done by `_deterministic_classify()` in `ml_pipeline/src/predict.py` — not the trained model. The formula computes a weighted `total` score (0–1) from three sub-scores, then applies fixed thresholds:

- **Normal** — `total < 0.30`
- **Elevated** — `0.30 ≤ total < 0.55`
- **Overload** — `total ≥ 0.55`

`total = typing_score × 0.40 + context_score × 0.35 + fatigue_score × 0.25`

**Typing group** (`typing_score = wpm_c×0.40 + back_c×0.40 + iki_c×0.20`):

| Metric | No stress (component=0) | Half (component=0.5) | Max stress (component=1) | Max adds to total |
|---|---|---|---|---|
| Typing rate (WPM) | ≤ 35 WPM | 57 WPM | ≥ 80 WPM | +0.16 |
| Backspace ratio | ≤ 6% | 12.5% | ≥ 19% | +0.16 |
| Inter-key interval | ≥ 230 ms (slow) | 165 ms | ≤ 100 ms (fast) | +0.08 |

**Context group** (`context_score = sw_c×0.45 + ide_c×0.35 + ctx_c×0.20`):

| Metric | No stress | Half | Max stress | Max adds to total |
|---|---|---|---|---|
| App switches/h | 0 | 18/h | ≥ 35/h | +0.158 |
| IDE focus ratio | ≥ 75% | 42% | ≤ 10% | +0.123 |
| Context switches/h | 0 | 12.5/h | ≥ 25/h | +0.070 |

**Fatigue group** (`fatigue_score = brk_c×0.50 + ses_c×0.30 + mtg_c×0.20`):

| Metric | No stress | Half | Max stress | Max adds to total |
|---|---|---|---|---|
| Time since break | 0 min | 40 min | ≥ 80 min | +0.125 |
| Session duration | 0 min | 60 min | ≥ 120 min | +0.075 |
| Meetings today | 0 | 3 | ≥ 6 | +0.050 |

**Key constraint:** No single metric group maxed out can reach Overload alone (typing tops at +0.40, context at +0.35, fatigue at +0.25 — all below 0.55). Overload requires at least two groups to be significantly stressed simultaneously.

The browser form defaults (WPM=50, backspace=8%, etc.) produce `total ≈ 0.295` — Normal, right at the boundary. Only the Windows agent sends real behavioural data.

---

## Running the App in Windows (no WSL2)

All three components can run natively on Windows. Open three separate PowerShell/Command Prompt terminals.

### One-time prerequisites

**Python 3.11+**
Download and install from [python.org](https://www.python.org/downloads/). During install, check **"Add Python to PATH"**.

**Ruby 3.3.x via RubyInstaller**
1. Download **Ruby+Devkit 3.3.x (x64)** from [rubyinstaller.org/downloads](https://rubyinstaller.org/downloads/)
2. Run the installer — check "Add Ruby executables to your PATH"
3. At the final screen, keep "Run `ridk install`" checked and press Enter to install the MSYS2 toolchain (required for native gem extensions)

**Install Bundler and gems**
```powershell
gem install bundler
cd D:\Code_Projects\MindPatch---FYP
bundle install
```

**Database setup (first time only)**
```powershell
bundle exec rails db:create db:migrate db:seed
```

---

### Terminal 1 — Flask ML Service

```powershell
cd D:\Code_Projects\MindPatch---FYP
python -m venv .venv
.venv\Scripts\activate
pip install -r ml_pipeline\requirements.txt

# Train the model (first time only, ~1–2 min)
python ml_pipeline\run_pipeline.py --skip-eval

# Start the Flask service
python ml_service\app.py
# Listening on http://localhost:5001
```

On subsequent starts, just:
```powershell
.venv\Scripts\activate
python ml_service\app.py
```

---

### Terminal 2 — Rails App

```powershell
cd D:\Code_Projects\MindPatch---FYP
bundle exec rails server -b 0.0.0.0 -p 3000
# Open http://localhost:3000
```

> `bin/dev` is a bash script and won't run natively on Windows — use `bundle exec rails server` directly. The CSS is pre-compiled so the app renders correctly without the TailwindCSS watcher. If you need live CSS rebuilds during development, run `bundle exec rails tailwindcss:watch` in a fourth terminal.

---

### Terminal 3 — Desktop Monitoring Agent

```powershell
cd D:\Code_Projects\MindPatch---FYP\monitoring_agent
pip install -r requirements.txt
python agent.py
```

Or just double-click `start_agent.bat`.

---

### If a port is already in use (Windows)

WSL2's `fuser` is not available on native Windows. Use:
```powershell
netstat -ano | findstr :5001    # find the PID using port 5001
taskkill /PID <pid> /F          # kill it

netstat -ano | findstr :3000
taskkill /PID <pid> /F
```

### PowerShell execution policy (if scripts are blocked)

If PowerShell blocks `.ps1` scripts (e.g. the venv activate script):
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

## Common Commands

### Rails
```bash
bundle exec rails db:migrate          # run pending migrations
bundle exec rails db:seed             # seed interventions
bundle exec rails console             # Rails REPL
bundle exec rails routes              # list all routes
```

### Linting & security
```bash
bin/rubocop                           # Ruby style (omakase config)
bin/brakeman --no-pager               # Rails security static analysis
bin/bundler-audit                     # known CVEs in gems
bin/importmap audit                   # JS dependency security
```

### ML pipeline
```bash
# Retrain model from scratch
cd ml_pipeline && python3 run_pipeline.py

# Run a single prediction from CLI
python3 ml_pipeline/src/predict.py

# Check ML service health
curl http://localhost:5001/health
curl http://localhost:5001/model/info
```

---

## CI Pipeline

GitHub Actions (`.github/workflows/ci.yml`) runs on every push to `main` and all PRs:
- `scan_ruby`: Brakeman + Bundler Audit
- `scan_js`: Importmap audit
- `lint`: RuboCop with omakase style

There are no automated Rails tests in this project — manual browser testing is the primary verification method.

---

## Deployment

Deployment uses **Kamal** (Docker-based). Config in `config/deploy.yml`. The image name is `mindpatch`. The Dockerfile is at the repo root.

```bash
bin/kamal deploy          # full deploy
bin/kamal app exec --interactive --reuse "bin/rails console"   # production console
bin/kamal app logs -f     # tail logs
```

The ML service is **not** containerised separately in the current Kamal config — in production the Flask service would need to be started alongside the Rails container or hosted separately, with `ML_SERVICE_URL` pointing to it.

---

## Notable Patterns & Constraints

- **`MlService`** (`app/services/ml_service.rb`) uses a 3-second hard timeout (`open_timeout` + `read_timeout`). If the Flask service is unreachable, it raises `MlService::ServiceUnavailableError`, which controllers rescue and return a 503.
- **`PredictionsController`** skips CSRF verification (`skip_before_action :verify_authenticity_token`) because the monitoring page posts JSON from vanilla JS. The CSRF token is still passed in the `X-CSRF-Token` header.
- The monitoring page simulates a production desktop agent — in a real deployment the behavioural signals would come from OS-level hooks, not user-editable form fields.
- `Intervention.sample` is used to select a random intervention matching the user's preferred category (`preference_intervention_type`). Passing `"all"` skips category filtering.
- `DashboardController` calls `MlService.health` and `MlService.model_info` on every page load; the rescue-less calls in `MlService` return safe defaults if the Flask service is down.
