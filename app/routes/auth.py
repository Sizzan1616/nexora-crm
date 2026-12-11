from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo, ValidationError
from app.extensions import db, limiter
from app.models.user import User

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


class LoginForm(FlaskForm):
    email = StringField("Email Address", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Sign In")


class RegisterForm(FlaskForm):
    full_name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=100)])
    business_name = StringField("Business / Enterprise Name", validators=[DataRequired(), Length(min=2, max=150)])
    email = StringField("Business Email", validators=[DataRequired(), Email(), Length(max=180)])
    phone = StringField("Phone / WhatsApp Number", validators=[Length(max=25)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6, max=100)])
    confirm_password = PasswordField("Confirm Password", validators=[DataRequired(), EqualTo("password", message="Passwords must match.")])
    submit = SubmitField("Create Business Account")

    def validate_email(self, field):
        if User.query.filter_by(email=field.data.lower().strip()).first():
            raise ValidationError("An account with this email address already exists.")


class ForgotPasswordForm(FlaskForm):
    email = StringField("Registered Email", validators=[DataRequired(), Email()])
    submit = SubmitField("Request Password Reset")


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute")
def login():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("main.dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        user = User.query.filter_by(email=email).first()

        if user and user.check_password(form.password.data):
            if not user.is_active:
                flash("Your account has been suspended by an administrator. Please contact support.", "danger")
                return render_template("auth/login.html", form=form)

            user.last_login_at = datetime.utcnow()
            
            # Log login activity
            from app.models import ActivityLog
            login_log = ActivityLog(
                user_id=user.id,
                business_name=user.business_name,
                action="User Login",
                description=f"User {user.email} logged in successfully.",
                ip_address=request.remote_addr
            )
            db.session.add(login_log)
            db.session.commit()

            login_user(user, remember=True)

            # --- Subscription expiry alerts on login (client only) ---
            if not user.is_admin and user.plan != "free" and user.subscription_end_date:
                from app.services.subscription_service import SubscriptionService
                from flask import current_app
                SubscriptionService.check_and_generate_alerts(current_app._get_current_object())

            flash(f"Welcome back, {user.full_name}!", "success")
            next_page = request.args.get("next")
            if next_page and next_page.startswith("/"):
                return redirect(next_page)
            if user.is_admin:
                flash(f"Welcome back, {user.full_name}! Super-Admin Console is ready.", "success")
                return redirect(url_for("admin.dashboard"))
            return redirect(url_for("main.dashboard"))
        else:
            flash("Invalid email or password. Please verify your credentials.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = RegisterForm()
    if form.validate_on_submit():
        # Public registration creates strictly 'client' role accounts
        user = User(
            full_name=form.full_name.data.strip(),
            business_name=form.business_name.data.strip(),
            email=form.email.data.lower().strip(),
            phone=form.phone.data.strip() if form.phone.data else None,
            role="client",
            is_active=True
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        flash("Your business account has been created successfully!", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been signed out successfully.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    form = ForgotPasswordForm()
    reset_requested = False
    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        user = User.query.filter_by(email=email).first()
        reset_requested = True
        # Transparent workflow: We don't falsely claim to send email when SMTP is unconfigured
        if user:
            flash(
                "Password reset request received. In this demonstration environment, automatic email dispatch is not connected. "
                "Please reach out to the platform administrator or use the CLI command to reset credentials.",
                "info"
            )
        else:
            flash("If that email address exists in our system, reset instructions will be provided.", "info")
    return render_template("auth/forgot_password.html", form=form, reset_requested=reset_requested)
