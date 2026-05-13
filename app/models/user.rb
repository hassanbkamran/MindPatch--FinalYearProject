class User < ApplicationRecord
  has_many :work_sessions, dependent: :destroy
  has_many :cognitive_events, through: :work_sessions
  has_many :ema_responses, dependent: :destroy
  has_many :sus_responses, dependent: :destroy

  validates :name, presence: true
  validates :email, presence: true, uniqueness: true,
                    format: { with: URI::MailTo::EMAIL_REGEXP }
  validates :role, inclusion: { in: %w[developer support_staff researcher other] }, allow_blank: true

  INTERVENTION_TYPES = %w[breathing posture meditation focus_music all].freeze

  before_validation :set_defaults

  def active_session
    work_sessions.where(status: "active").order(started_at: :desc).first
  end

  def total_overload_events
    cognitive_events.where(label_id: 2).count
  end

  def average_workload_index
    cognitive_events.average(:workload_index)&.round(3) || 0
  end

  def sus_score
    sus_responses.order(completed_at: :desc).first&.total_score
  end

  private

  def set_defaults
    self.role ||= "developer"
    self.preference_intervention_type ||= "all"
    self.preference_break_duration ||= 30
    self.onboarding_completed = false if onboarding_completed.nil?
  end
end
