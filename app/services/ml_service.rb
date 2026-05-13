require "net/http"
require "json"

# MlService – bridges the Rails app to the MindPatch ML Flask service.
# All communication is fire-and-forget with a short timeout so the UI
# never hangs if the Python service is unavailable.
class MlService
  ML_BASE_URL = ENV.fetch("ML_SERVICE_URL", "http://localhost:5001")
  TIMEOUT_SECS = 3

  class ServiceUnavailableError < StandardError; end

  # POST /predict – returns a prediction hash or raises ServiceUnavailableError
  def self.predict(features_hash)
    uri = URI("#{ML_BASE_URL}/predict")
    response = post_json(uri, features_hash)
    JSON.parse(response.body)
  end

  # GET /health
  def self.health
    uri = URI("#{ML_BASE_URL}/health")
    res = get_request(uri)
    JSON.parse(res.body)
  rescue
    { "status" => "unreachable", "model_loaded" => false }
  end

  # GET /model/info
  def self.model_info
    uri = URI("#{ML_BASE_URL}/model/info")
    res = get_request(uri)
    JSON.parse(res.body)
  rescue
    {}
  end

  private

  def self.post_json(uri, body)
    http = Net::HTTP.new(uri.host, uri.port)
    http.open_timeout = TIMEOUT_SECS
    http.read_timeout = TIMEOUT_SECS
    req = Net::HTTP::Post.new(uri, "Content-Type" => "application/json")
    req.body = body.to_json
    http.request(req)
  rescue Net::OpenTimeout, Net::ReadTimeout, Errno::ECONNREFUSED => e
    raise ServiceUnavailableError, "ML service unreachable: #{e.message}"
  end

  def self.get_request(uri)
    http = Net::HTTP.new(uri.host, uri.port)
    http.open_timeout = TIMEOUT_SECS
    http.read_timeout = TIMEOUT_SECS
    http.request(Net::HTTP::Get.new(uri))
  end
end