class SusResponse < ApplicationRecord
  belongs_to :user

  SUS_QUESTIONS = [
    "I think that I would like to use this system frequently.",
    "I found the system unnecessarily complex.",
    "I thought the system was easy to use.",
    "I think that I would need the support of a technical person to use this system.",
    "I found the various functions in this system were well integrated.",
    "I thought there was too much inconsistency in this system.",
    "I would imagine that most people would learn to use this system very quickly.",
    "I found the system very cumbersome to use.",
    "I felt very confident using the system.",
    "I needed to learn a lot of things before I could get going with this system.",
  ].freeze

  ODD_QUESTIONS  = [1, 3, 5, 7, 9].freeze  # scored: answer - 1
  EVEN_QUESTIONS = [2, 4, 6, 8, 10].freeze # scored: 5 - answer

  validates :q1, :q2, :q3, :q4, :q5, :q6, :q7, :q8, :q9, :q10,
            numericality: { in: 1..5 }

  before_save :calculate_total_score

  def usability_grade
    case total_score
    when 90..100 then "A+ (Best Imaginable)"
    when 85..89  then "A  (Excellent)"
    when 80..84  then "B  (Good)"
    when 70..79  then "C  (OK)"
    when 60..69  then "D  (Poor)"
    else              "F  (Awful)"
    end
  end

  private

  def calculate_total_score
    raw = (q1 - 1) + (5 - q2) + (q3 - 1) + (5 - q4) + (q5 - 1) +
          (5 - q6) + (q7 - 1) + (5 - q8) + (q9 - 1) + (5 - q10)
    self.total_score = (raw * 2.5).round(2)
    self.completed_at ||= Time.current
  end
end
