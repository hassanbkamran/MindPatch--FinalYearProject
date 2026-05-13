class CreateSusResponses < ActiveRecord::Migration[8.1]
  def change
    create_table :sus_responses do |t|
      t.references :user, null: false, foreign_key: true
      t.integer :q1
      t.integer :q2
      t.integer :q3
      t.integer :q4
      t.integer :q5
      t.integer :q6
      t.integer :q7
      t.integer :q8
      t.integer :q9
      t.integer :q10
      t.float :total_score
      t.datetime :completed_at

      t.timestamps
    end
  end
end
