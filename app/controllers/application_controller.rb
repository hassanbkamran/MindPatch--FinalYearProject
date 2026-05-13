class ApplicationController < ActionController::Base
  allow_browser versions: :modern
  stale_when_importmap_changes

  before_action :set_current_user

  helper_method :current_user, :logged_in?

  def current_user
    @current_user ||= User.find_by(id: session[:user_id])
  end

  def logged_in?
    current_user.present?
  end

  def require_login
    unless logged_in?
      redirect_to new_user_path, alert: "Please create your profile to continue."
    end
  end

  private

  def set_current_user
    # Auto-create a demo user if none exists (single-user MVP mode)
    if session[:user_id].nil? && User.any?
      session[:user_id] = User.first.id
    end
  end
end
