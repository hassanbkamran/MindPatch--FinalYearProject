class EmaResponse < ApplicationRecord
  belongs_to :user
  belongs_to :work_session

  validates :focus_score, :stress_score, :fatigue_score, :productivity_score,
            numericality: { in: 1..7 }

  before_validation :set_recorded_at

  def overall_wellbeing
    # Invert stress & fatigue (higher = worse), average across 4 dimensions
    ((focus_score + (8 - stress_score) + (8 - fatigue_score) + productivity_score) / 4.0).round(2)
  end

  private

  def set_recorded_at
    self.recorded_at ||= Time.current
  end
end
