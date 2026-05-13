class DashboardController < ApplicationController
  before_action :require_login

  def index
    @user = current_user
    @active_session = @user.active_session
    @recent_events = @user.cognitive_events.recent.limit(10)
    @total_sessions = @user.work_sessions.count
    @total_overloads = @user.total_overload_events
    @avg_workload = @user.average_workload_index
    @ml_status = MlService.health
    @model_info = MlService.model_info
    @weekly_events = @user.cognitive_events
                          .where(triggered_at: 7.days.ago..)
                          .group_by_day(:triggered_at)
                          .count rescue {}
    @interventions = Intervention.active.limit(3)
    @latest_ema = @user.ema_responses.order(recorded_at: :desc).first
  end
end
