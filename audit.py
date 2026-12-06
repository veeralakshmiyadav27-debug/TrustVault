
import hashlib
import json

from datetime import datetime, timezone

from sqlalchemy import select

from extensions import db
from models import AuditLog


def normalize_timestamp(timestamp):
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    else:
        timestamp = timestamp.astimezone(timezone.utc)

    return timestamp.replace(
        tzinfo=None
    ).isoformat(timespec="microseconds")


def calculate_audit_hash(
    actor_id,
    action,
    document_id,
    details,
    timestamp,
    previous_hash
):
    audit_data = {
        "actor_id": actor_id,
        "action": action,
        "document_id": document_id,
        "details": details,
        "timestamp": timestamp,
        "previous_hash": previous_hash
    }

    canonical_data = json.dumps(
        audit_data,
        sort_keys=True,
        separators=(",", ":")
    )

    return hashlib.sha256(
        canonical_data.encode("utf-8")
    ).hexdigest()


def calculate_legacy_hash(
    actor_id,
    action,
    document_id,
    details,
    previous_hash
):
    audit_data = {
        "actor_id": actor_id,
        "action": action,
        "document_id": document_id,
        "details": details,
        "previous_hash": previous_hash
    }

    canonical_data = json.dumps(
        audit_data,
        sort_keys=True,
        separators=(",", ":")
    )

    return hashlib.sha256(
        (previous_hash + canonical_data).encode("utf-8")
    ).hexdigest()


def create_audit_log(
    actor_id,
    action,
    document_id=None,
    details=None
):
    latest_log = db.session.execute(
        select(AuditLog)
        .order_by(AuditLog.id.desc())
    ).scalars().first()

    previous_hash = (
        latest_log.current_hash
        if latest_log
        else "GENESIS"
    )

    timestamp = datetime.now(timezone.utc)

    current_hash = calculate_audit_hash(
        actor_id=actor_id,
        action=action,
        document_id=document_id,
        details=details,
        timestamp=normalize_timestamp(timestamp),
        previous_hash=previous_hash
    )

    log = AuditLog(
        actor_id=actor_id,
        action=action,
        document_id=document_id,
        details=details,
        timestamp=timestamp,
        previous_hash=previous_hash,
        current_hash=current_hash
    )

    db.session.add(log)
    db.session.flush()

    return log


def verify_audit_chain():
    logs = db.session.execute(
        select(AuditLog).order_by(AuditLog.id.asc())
    ).scalars().all()

    previous_hash = "GENESIS"

    for log in logs:

        if log.previous_hash != previous_hash:
            return False

        timestamp_value = normalize_timestamp(log.timestamp)

        new_hash = calculate_audit_hash(
            actor_id=log.actor_id,
            action=log.action,
            document_id=log.document_id,
            details=log.details,
            timestamp=timestamp_value,
            previous_hash=log.previous_hash
        )

        old_hash = calculate_legacy_hash(
            actor_id=log.actor_id,
            action=log.action,
            document_id=log.document_id,
            details=log.details,
            previous_hash=log.previous_hash
        )

        if log.current_hash not in (new_hash, old_hash):
            return False

        previous_hash = log.current_hash

    return True


# =========================================
# DATABASE-LEVEL AUDIT LOG PROTECTION
# =========================================

def install_audit_log_protection():

    dialect = db.engine.dialect.name

    with db.engine.begin() as connection:

        if dialect == "sqlite":

            connection.exec_driver_sql("""
                CREATE TRIGGER IF NOT EXISTS
                prevent_audit_log_update
                BEFORE UPDATE ON audit_logs
                BEGIN
                    SELECT RAISE(
                        ABORT,
                        'Audit logs cannot be modified.'
                    );
                END;
            """)

            connection.exec_driver_sql("""
                CREATE TRIGGER IF NOT EXISTS
                prevent_audit_log_delete
                BEFORE DELETE ON audit_logs
                BEGIN
                    SELECT RAISE(
                        ABORT,
                        'Audit logs cannot be deleted.'
                    );
                END;
            """)

        elif dialect == "postgresql":

            connection.exec_driver_sql("""
                CREATE OR REPLACE FUNCTION
                prevent_audit_log_mutation()
                RETURNS TRIGGER
                LANGUAGE plpgsql
                AS $$
                BEGIN
                    RAISE EXCEPTION
                    'Audit logs cannot be modified or deleted.';
                END;
                $$;
            """)

            connection.exec_driver_sql("""
                DROP TRIGGER IF EXISTS
                prevent_audit_log_mutation_trigger
                ON audit_logs;
            """)

            connection.exec_driver_sql("""
                CREATE TRIGGER
                prevent_audit_log_mutation_trigger
                BEFORE UPDATE OR DELETE ON audit_logs
                FOR EACH ROW
                EXECUTE FUNCTION prevent_audit_log_mutation();
            """)

        else:
            raise RuntimeError(
                f"Unsupported database dialect: {dialect}"
            )
