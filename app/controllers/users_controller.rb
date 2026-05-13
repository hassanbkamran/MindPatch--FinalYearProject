class UsersController < ApplicationController
  def new
    @user = User.new
  end

  def create
    @user = User.new(user_params)
    @user.onboarding_completed = true
    if @user.save
      session[:user_id] = @user.id
      Intervention.seed_defaults! if Intervention.none?
      redirect_to dashboard_index_path, notice: "Welcome to MindPatch, #{@user.name}!"
    else
      render :new, status: :unprocessable_entity
    end
  end

  def show
    @user = current_user
    redirect_to new_user_path unless @user
  end

  def edit
    @user = current_user
  end

  def update
    @user = current_user
    if @user.update(user_params)
      redirect_to user_show_path, notice: "Profile updated."
    else
      render :edit, status: :unprocessable_entity
    end
  end

  private

  def user_params
    params.require(:user).permit(
      :name, :email, :role,
      :preference_intervention_type, :preference_break_duration
    )
  end
end