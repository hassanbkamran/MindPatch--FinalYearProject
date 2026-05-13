class Intervention < ApplicationRecord
  CATEGORIES = %w[breathing posture meditation focus_music mindfulness].freeze

  validates :title, presence: true
  validates :category, inclusion: { in: CATEGORIES }
  validates :duration_seconds, numericality: { greater_than: 0, less_than_or_equal_to: 120 }

  scope :active, -> { where(active: true) }
  scope :by_category, ->(cat) { where(category: cat) }

  def duration_label
    if duration_seconds < 60
      "#{duration_seconds}s"
    else
      "#{duration_seconds / 60}m #{duration_seconds % 60}s"
    end
  end

  def self.seed_defaults!
    load Rails.root.join("db/seeds.rb")
  end
end
