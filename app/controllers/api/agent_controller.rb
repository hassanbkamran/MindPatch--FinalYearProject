module Api
  class AgentController < ApplicationController
    skip_before_action :verify_authenticity_token
    skip_before_action :set_current_user
    before_action :authenticate_agent

    # POST /api/agent/prediction
    # Called by the Windows desktop monitoring agent every 5 minutes.
    def prediction
      # Use the most recently started active session (works for any user in this MVP)
      session_obj = WorkSession.where(status: "active").order(started_at: :desc).first

      unless session_obj
        render json: { error: "No active session" }, status: :unprocessable_entity
        return
      end

      event = session_obj.cognitive_events.create!(
        label_id:               params[:label_id].to_i,
        label_name:             params[:label_name].to_s,
        confidence:             params[:confidence].to_f,
        workload_index:         params[:workload_index].to_f,
        fatigue_score:          params[:fatigue_score].to_f,
        raw_features:           params[:features].to_unsafe_h.to_json,
        triggered_at:           Time.current,
        intervention_delivered: params[:label_id].to_i >= 2,
      )

      render json: { event_id: event.id, status: "stored" }
    end

    private

    def authenticate_agent
      token    = request.headers["X-Agent-Token"]
      expected = ENV.fetch("AGENT_API_TOKEN", "mindpatch-agent")
      render json: { error: "Unauthorized" }, status: :unauthorized unless token == expected
    end
  end
end
