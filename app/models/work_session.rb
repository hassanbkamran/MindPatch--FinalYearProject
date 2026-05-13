class WorkSession < ApplicationRecord
  belongs_to :user
  has_many :cognitive_events, dependent: :destroy
  has_many :ema_responses, dependent: :destroy

  validates :status, inclusion: { in: %w[active paused completed] }
  before_validation :set_defaults

  scope :active, -> { where(status: "active") }
  scope :completed, -> { where(status: "completed") }
  scope :recent, -> { order(started_at: :desc) }

  def duration_minutes
    finish = ended_at || Time.current
    ((finish - started_at) / 60).round
  end

  def overload_count
    cognitive_events.where(label_id: 2).count
  end

  def elevated_count
    cognitive_events.where(label_id: 1).count
  end

  def end_session!
    update!(status: "completed", ended_at: Time.current)
  end

  private

  def set_defaults
    self.status ||= "active"
    self.started_at ||= Time.current
  end
end
