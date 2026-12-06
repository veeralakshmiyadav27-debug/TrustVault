
from flask import Blueprint, render_template
from flask_login import login_required, current_user
from sqlalchemy import or_

from extensions import db
from models import AuditLog, Document
from audit import verify_audit_chain


audit_bp = Blueprint("audit", __name__)


@audit_bp.route("/audit-logs")
@login_required
def audit_logs():

    owned_document_ids = db.session.query(
        Document.id
    ).filter(
        Document.owner_id == current_user.id
    ).subquery()

    logs = AuditLog.query.filter(
        or_(
            AuditLog.actor_id == current_user.id,
            AuditLog.document_id.in_(
                db.session.query(owned_document_ids.c.id)
            )
        )
    ).order_by(
        AuditLog.id.desc()
    ).limit(200).all()

    chain_valid = verify_audit_chain()

    return render_template(
        "audit_logs.html",
        logs=logs,
        chain_valid=chain_valid
    )
