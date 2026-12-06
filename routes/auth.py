
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, current_app
)

from flask_login import (
    login_user, logout_user, login_required, current_user
)

from sqlalchemy import or_

from extensions import db, limiter
from models import User
from audit import create_audit_log


auth_bp = Blueprint("auth", __name__)


def record_auth_event(actor_id, action, details):
    try:
        create_audit_log(
            actor_id=actor_id,
            action=action,
            document_id=None,
            details=details
        )
        db.session.commit()
        return True

    except Exception:
        db.session.rollback()
        current_app.logger.exception(
            "Authentication audit logging failed."
        )
        return False


# REGISTER
@auth_bp.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        if not username or not email or not password:
            flash("All fields are required.", "error")
            return redirect(url_for("auth.register"))

        if len(username) > 50 or len(email) > 120:
            flash("Username or email is too long.", "error")
            return redirect(url_for("auth.register"))

        if len(password) < 8:
            flash(
                "Password must contain at least 8 characters.",
                "error"
            )
            return redirect(url_for("auth.register"))

        existing_user = User.query.filter(
            or_(
                User.username == username,
                User.email == email
            )
        ).first()

        if existing_user:
            flash(
                "Username or email already exists.",
                "error"
            )
            return redirect(url_for("auth.register"))

        user = User(
            username=username,
            email=email
        )

        user.set_password(password)

        try:
            db.session.add(user)
            db.session.commit()

        except Exception:
            db.session.rollback()
            current_app.logger.exception(
                "User registration failed."
            )
            flash(
                "Registration failed. Please try again.",
                "error"
            )
            return redirect(url_for("auth.register"))

        flash(
            "Registration successful. Please log in.",
            "success"
        )

        return redirect(url_for("auth.login"))

    return render_template("register.html")


# LOGIN
@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        user = User.query.filter_by(
            email=email
        ).first()

        if user and user.check_password(password):

            if not record_auth_event(
                actor_id=user.id,
                action="LOGIN",
                details="Successful login."
            ):
                flash(
                    "Login is temporarily unavailable. Please try again.",
                    "error"
                )
                return redirect(url_for("auth.login"))

            login_user(user)

            flash("Login successful.", "success")

            return redirect(url_for("dashboard"))

        record_auth_event(
            actor_id=user.id if user else None,
            action="LOGIN_FAILED",
            details="Failed login attempt."
        )

        flash(
            "Invalid email or password.",
            "error"
        )

    return render_template("login.html")


# LOGOUT
@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():

    user_id = current_user.id

    if not record_auth_event(
        actor_id=user_id,
        action="LOGOUT",
        details="User logged out."
    ):
        flash(
            "Logout could not be recorded. Please try again.",
            "error"
        )
        return redirect(url_for("dashboard"))

    logout_user()

    flash(
        "You have been logged out.",
        "success"
    )

    return redirect(url_for("auth.login"))
