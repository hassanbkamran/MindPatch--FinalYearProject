class WorkSessionsController < ApplicationController
  before_action :require_login
  before_action :set_session, only: %i[show destroy end_session]

  def index
    @sessions = current_user.work_sessions.recent.limit(20)
  end

  def show
    @events = @work_session.cognitive_events.recent
    @emas   = @work_session.ema_responses.order(recorded_at: :desc)
  end

  def new
    @work_session = current_user.work_sessions.build
  end

  def create
    # End any existing active session first
    current_user.active_session&.end_session!

    @work_session = current_user.work_sessions.build(
      status: "active",
      started_at: Time.current,
      notes: params.dig(:work_session, :notes)
    )
    if @work_session.save
      redirect_to monitoring_index_path, notice: "Session started. MindPatch is monitoring your cognitive load."
    else
      render :new, status: :unprocessable_entity
    end
  end

  def destroy
    @work_session.end_session!
    redirect_to work_sessions_path, notice: "Session ended."
  end

  def end_session
    @work_session.end_session!
    redirect_to work_session_path(@work_session), notice: "Session completed."
  end

  private

  def set_session
    @work_session = current_user.work_sessions.find(params[:id])
  end
end