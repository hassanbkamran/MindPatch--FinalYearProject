class CreateUsers < ActiveRecord::Migration[8.1]
  def change
    create_table :users do |t|
      t.string :name
      t.string :email
      t.string :role
      t.string :preference_intervention_type
      t.integer :preference_break_duration
      t.boolean :onboarding_completed

      t.timestamps
    end
  end
end
