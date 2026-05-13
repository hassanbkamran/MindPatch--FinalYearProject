class MonitoringController < ApplicationController
  before_action :require_login

  def index
    @user = current_user
    @active_session = @user.active_session
    @recent_events = @active_session&.cognitive_events&.recent&.limit(5) || []
    @ml_online = MlService.health["model_loaded"] rescue false
    last_event = @active_session&.cognitive_events&.order(triggered_at: :desc)&.first
    @agent_active = last_event.present? && last_event.triggered_at > 35.seconds.ago
  end

  # GET /monitoring/events?since_id=<id>
  # Returns cognitive events newer than since_id for the live event log poll.
  def recent_events
    session_obj = current_user.active_session
    render json: [] and return unless session_obj

    since_id = params[:since_id].to_i
    events = session_obj.cognitive_events
      .where("id > ?", since_id)
      .order(triggered_at: :desc)
      .limit(20)

    render json: events.map { |e|
      {
        id:            e.id,
        label_id:      e.label_id,
        label_name:    e.label_name,
        confidence:    e.confidence.to_f,
        workload_index: e.workload_index.to_f,
        fatigue_score: e.fatigue_score.to_f,
        triggered_at:  e.triggered_at.strftime("%H:%M:%S"),
      }
    }
  end
end