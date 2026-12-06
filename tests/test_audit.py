
import pytest

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models import AuditLog
from audit import create_audit_log, verify_audit_chain


def test_empty_audit_chain_is_valid(app):
    with app.app_context():
        assert verify_audit_chain() is True


def test_audit_log_creation(app):
    with app.app_context():
        log = create_audit_log(
            actor_id=None,
            action="TEST_EVENT",
            document_id=None,
            details="Automated audit test."
        )

        db.session.commit()

        assert log.id is not None
        assert log.action == "TEST_EVENT"
        assert len(log.current_hash) == 64


def test_audit_chain_verification(app):
    with app.app_context():
        create_audit_log(
            actor_id=None,
            action="TEST_EVENT",
            details="Verify audit chain."
        )

        db.session.commit()

        assert verify_audit_chain() is True


def test_audit_log_update_is_blocked(app):
    with app.app_context():
        create_audit_log(
            actor_id=None,
            action="UPDATE_TEST",
            details="Test update protection."
        )

        db.session.commit()

        with pytest.raises(SQLAlchemyError):
            db.session.execute(
                text("""
                    UPDATE audit_logs
                    SET details = 'Modified'
                    WHERE action = 'UPDATE_TEST'
                """)
            )

        db.session.rollback()

        assert verify_audit_chain() is True


def test_audit_log_delete_is_blocked(app):
    with app.app_context():
        create_audit_log(
            actor_id=None,
            action="DELETE_TEST",
            details="Test delete protection."
        )

        db.session.commit()

        with pytest.raises(SQLAlchemyError):
            db.session.execute(
                text("""
                    DELETE FROM audit_logs
                    WHERE action = 'DELETE_TEST'
                """)
            )

        db.session.rollback()

        assert verify_audit_chain() is True
