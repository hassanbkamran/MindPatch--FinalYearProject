class SusController < ApplicationController
  before_action :require_login

  def new
    @sus = SusResponse.new
  end

  def create
    @sus = current_user.sus_responses.build(sus_params)
    if @sus.save
      redirect_to sus_show_path, notice: "SUS completed! Your usability score has been recorded."
    else
      render :new, status: :unprocessable_entity
    end
  end

  def show
    @sus = current_user.sus_responses.order(completed_at: :desc).first
    redirect_to sus_new_path, notice: "No SUS completed yet." unless @sus
  end

  private

  def sus_params
    params.require(:sus_response).permit(:q1, :q2, :q3, :q4, :q5,
                                          :q6, :q7, :q8, :q9, :q10)
  end
end