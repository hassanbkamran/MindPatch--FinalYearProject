class EmaController < ApplicationController
  before_action :require_login

  def index
    @responses = current_user.ema_responses.order(recorded_at: :desc).limit(20)
  end

  def new
    @session_obj = current_user.active_session ||
                   current_user.work_sessions.recent.first
    @ema = EmaResponse.new
  end

  def create
    session_obj = current_user.active_session ||
                  current_user.work_sessions.recent.first

    unless session_obj
      redirect_to new_work_session_path, alert: "Start a session before recording an EMA."
      return
    end

    @ema = session_obj.ema_responses.build(ema_params)
    @ema.user = current_user

    if @ema.save
      redirect_to dashboard_index_path, notice: "EMA recorded. Thank you for the check-in!"
    else
      @session_obj = session_obj
      render :new, status: :unprocessable_entity
    end
  end

  private

  def ema_params
    params.require(:ema_response).permit(
      :focus_score, :stress_score, :fatigue_score,
      :productivity_score, :notes
    )
  end
end