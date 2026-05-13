class CreateInterventions < ActiveRecord::Migration[8.1]
  def change
    create_table :interventions do |t|
      t.string :title
      t.string :category
      t.text :description
      t.integer :duration_seconds
      t.string :content_url
      t.boolean :active

      t.timestamps
    end
  end
end
