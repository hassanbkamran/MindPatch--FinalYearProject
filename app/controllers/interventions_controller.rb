class InterventionsController < ApplicationController
  before_action :require_login

  def index
    @interventions = Intervention.active.order(:category, :title)
    @by_category = @interventions.group_by(&:category)
  end

  def show
    @intervention = Intervention.find(params[:id])
  end
end