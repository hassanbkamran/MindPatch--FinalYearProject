class CreateCognitiveEvents < ActiveRecord::Migration[8.1]
  def change
    create_table :cognitive_events do |t|
      t.references :work_session, null: false, foreign_key: true
      t.integer :label_id
      t.string :label_name
      t.float :confidence
      t.float :workload_index
      t.float :fatigue_score
      t.text :raw_features
      t.datetime :triggered_at
      t.boolean :intervention_delivered

      t.timestamps
    end
  end
end
