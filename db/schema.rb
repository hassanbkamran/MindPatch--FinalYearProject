# This file is auto-generated from the current state of the database. Instead
# of editing this file, please use the migrations feature of Active Record to
# incrementally modify your database, and then regenerate this schema definition.
#
# This file is the source Rails uses to define your schema when running `bin/rails
# db:schema:load`. When creating a new database, `bin/rails db:schema:load` tends to
# be faster and is potentially less error prone than running all of your
# migrations from scratch. Old migrations may fail to apply correctly if those
# migrations use external dependencies or application code.
#
# It's strongly recommended that you check this file into your version control system.

ActiveRecord::Schema[8.1].define(version: 2026_03_16_183803) do
  create_table "cognitive_events", force: :cascade do |t|
    t.float "confidence"
    t.datetime "created_at", null: false
    t.float "fatigue_score"
    t.boolean "intervention_delivered"
    t.integer "label_id"
    t.string "label_name"
    t.text "raw_features"
    t.datetime "triggered_at"
    t.datetime "updated_at", null: false
    t.integer "work_session_id", null: false
    t.float "workload_index"
    t.index ["work_session_id"], name: "index_cognitive_events_on_work_session_id"
  end

  create_table "ema_responses", force: :cascade do |t|
    t.datetime "created_at", null: false
    t.integer "fatigue_score"
    t.integer "focus_score"
    t.text "notes"
    t.integer "productivity_score"
    t.datetime "recorded_at"
    t.integer "stress_score"
    t.datetime "updated_at", null: false
    t.integer "user_id", null: false
    t.integer "work_session_id", null: false
    t.index ["user_id"], name: "index_ema_responses_on_user_id"
    t.index ["work_session_id"], name: "index_ema_responses_on_work_session_id"
  end

  create_table "interventions", force: :cascade do |t|
    t.boolean "active"
    t.string "category"
    t.string "content_url"
    t.datetime "created_at", null: false
    t.text "description"
    t.integer "duration_seconds"
    t.string "title"
    t.datetime "updated_at", null: false
  end

  create_table "sus_responses", force: :cascade do |t|
    t.datetime "completed_at"
    t.datetime "created_at", null: false
    t.integer "q1"
    t.integer "q10"
    t.integer "q2"
    t.integer "q3"
    t.integer "q4"
    t.integer "q5"
    t.integer "q6"
    t.integer "q7"
    t.integer "q8"
    t.integer "q9"
    t.float "total_score"
    t.datetime "updated_at", null: false
    t.integer "user_id", null: false
    t.index ["user_id"], name: "index_sus_responses_on_user_id"
  end

  create_table "users", force: :cascade do |t|
    t.datetime "created_at", null: false
    t.string "email"
    t.string "name"
    t.boolean "onboarding_completed"
    t.integer "preference_break_duration"
    t.string "preference_intervention_type"
    t.string "role"
    t.datetime "updated_at", null: false
  end

  create_table "work_sessions", force: :cascade do |t|
    t.datetime "created_at", null: false
    t.datetime "ended_at"
    t.text "notes"
    t.datetime "started_at"
    t.string "status"
    t.datetime "updated_at", null: false
    t.integer "user_id", null: false
    t.index ["user_id"], name: "index_work_sessions_on_user_id"
  end

  add_foreign_key "cognitive_events", "work_sessions"
  add_foreign_key "ema_responses", "users"
  add_foreign_key "ema_responses", "work_sessions"
  add_foreign_key "sus_responses", "users"
  add_foreign_key "work_sessions", "users"
end
