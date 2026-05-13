class PredictionsController < ApplicationController
  before_action :require_login
  skip_before_action :verify_authenticity_token, only: [:create]

  CONFIDENCE_THRESHOLD = 0.75

  # POST /predictions – called by the monitoring JS panel
  def create
    features = prediction_params
    session_obj = current_user.active_session

    unless session_obj
      render json: { error: "No active session" }, status: :unprocessable_entity
      return
    end

    begin
      result = MlService.predict(features)

      # Persist the cognitive event
      event = session_obj.cognitive_events.create!(
        label_id:             result["label_id"],
        label_name:           result["label_name"],
        confidence:           result["confidence"],
        workload_index:       result["workload_index"],
        fatigue_score:        result["fatigue_score"],
        raw_features:         features.to_json,
        triggered_at:         Time.current,
        intervention_delivered: result["label_id"] == 2,
      )

      intervention = nil
      if result["label_id"] >= 1 && result["confidence"].to_f >= CONFIDENCE_THRESHOLD
        category = current_user.preference_intervention_type == "all" ? nil : current_user.preference_intervention_type
        scope = Intervention.active
        scope = scope.by_category(category) if category
        intervention = scope.sample
      end

      render json: {
        event_id:       event.id,
        label_id:       result["label_id"],
        label_name:     result["label_name"],
        confidence:     result["confidence"],
        probabilities:  result["probabilities"],
        workload_index: result["workload_index"],
        fatigue_score:  result["fatigue_score"],
        intervention:   intervention ? {
          id:          intervention.id,
          title:       intervention.title,
          category:    intervention.category,
          description: intervention.description,
          duration:    intervention.duration_seconds,
        } : nil,
      }
    rescue MlService::ServiceUnavailableError
      render json: { error: "MindPatch AI engine is starting up. Please wait." }, status: :service_unavailable
    rescue => e
      render json: { error: e.message }, status: :internal_server_error
    end
  end

  private

  def prediction_params
    params.require(:features).permit(
      :typing_rate_wpm, :backspace_ratio, :inter_key_interval_ms,
      :app_switches_per_hour, :ide_focus_ratio, :session_duration_minutes,
      :context_switches_per_hour, :calendar_meetings_today,
      :time_since_break_minutes, :hour_of_day, :day_of_week,
      :scroll_speed_norm, :mouse_velocity_norm, :notification_dismissals
    ).to_h.transform_values(&:to_f)
  end
end
