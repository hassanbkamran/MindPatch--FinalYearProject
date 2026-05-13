class CreateEmaResponses < ActiveRecord::Migration[8.1]
  def change
    create_table :ema_responses do |t|
      t.references :user, null: false, foreign_key: true
      t.references :work_session, null: false, foreign_key: true
      t.integer :focus_score
      t.integer :stress_score
      t.integer :fatigue_score
      t.integer :productivity_score
      t.text :notes
      t.datetime :recorded_at

      t.timestamps
    end
  end
end
