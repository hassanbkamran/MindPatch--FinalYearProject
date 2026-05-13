Rails.application.routes.draw do
  root "users#new"

  # User profile
  get    "profile/new",    to: "users#new",    as: :new_user
  post   "profile",        to: "users#create", as: :users
  get    "profile",        to: "users#show",   as: :user_show
  get    "profile/edit",   to: "users#edit",   as: :edit_user
  patch  "profile",        to: "users#update"

  # Dashboard
  get "dashboard", to: "dashboard#index", as: :dashboard_index

  # Monitoring
  get "monitoring",        to: "monitoring#index",         as: :monitoring_index
  get "monitoring/events", to: "monitoring#recent_events", as: :monitoring_events

  # Work sessions
  resources :work_sessions, only: %i[index show new create destroy] do
    member do
      patch :end_session
    end
  end

  # Predictions (called by JS)
  post "predictions", to: "predictions#create", as: :predictions

  # Interventions
  get "interventions",      to: "interventions#index", as: :interventions
  get "interventions/:id",  to: "interventions#show",  as: :intervention

  # EMA
  get  "ema",       to: "ema#index",  as: :ema_index
  get  "ema/new",   to: "ema#new",    as: :ema_new
  post "ema",       to: "ema#create", as: :ema_create

  # SUS
  get  "sus/new",   to: "sus#new",    as: :sus_new
  post "sus",       to: "sus#create", as: :sus_create
  get  "sus",       to: "sus#show",   as: :sus_show

  # Agent API — token-authenticated, used by Windows desktop monitoring agent
  namespace :api do
    post "agent/prediction", to: "agent#prediction"
  end

  get "up" => "rails/health#show", as: :rails_health_check
end