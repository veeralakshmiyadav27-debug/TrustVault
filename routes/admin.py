
from functools import wraps

from flask import Blueprint, abort, render_template
from flask_login import current_user, login_required

from models import User, Document, AuditLog
from audit import verify_audit_chain


admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(view_function):
    @wraps(view_function)
    @login_required
    def wrapped_view(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)

        return view_function(*args, **kwargs)

    return wrapped_view


@admin_bp.route("/")
@admin_required
def dashboard():
    total_users = User.query.count()
    total_documents = Document.query.count()
    total_audit_events = AuditLog.query.count()

    chain_valid = verify_audit_chain()

    recent_logs = (
        AuditLog.query
        .order_by(AuditLog.id.desc())
        .limit(10)
        .all()
    )

    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        total_documents=total_documents,
        total_audit_events=total_audit_events,
        chain_valid=chain_valid,
        recent_logs=recent_logs,
    )


@admin_bp.route("/audit-logs")
@admin_required
def audit_logs():
    logs = (
        AuditLog.query
        .order_by(AuditLog.id.desc())
        .limit(500)
        .all()
    )

    chain_valid = verify_audit_chain()

    return render_template(
        "admin_audit_logs.html",
        logs=logs,
        chain_valid=chain_valid,
    )
