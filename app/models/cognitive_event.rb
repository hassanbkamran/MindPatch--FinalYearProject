class CognitiveEvent < ApplicationRecord
  belongs_to :work_session

  LABELS = { 0 => "Normal", 1 => "Elevated", 2 => "Overload" }.freeze
  BADGE_COLORS = { 0 => "green", 1 => "yellow", 2 => "red" }.freeze

  validates :label_id, inclusion: { in: [0, 1, 2] }
  validates :confidence, numericality: { greater_than_or_equal_to: 0, less_than_or_equal_to: 1 }

  before_validation :set_label_name

  scope :overloads, -> { where(label_id: 2) }
  scope :elevated, -> { where(label_id: 1) }
  scope :recent, -> { order(triggered_at: :desc) }

  def badge_color
    BADGE_COLORS[label_id] || "gray"
  end

  def raw_features_hash
    JSON.parse(raw_features || "{}")
  rescue JSON::ParserError
    {}
  end

  private

  def set_label_name
    self.label_name = LABELS[label_id] if label_id.present?
    self.triggered_at ||= Time.current
    self.intervention_delivered = false if intervention_delivered.nil?
  end
end
