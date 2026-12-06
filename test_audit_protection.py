from app import app
from extensions import db
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

with app.app_context():

    try:
        db.session.execute(
            text("""
                DELETE FROM audit_logs
                WHERE id = (
                    SELECT MIN(id) FROM audit_logs
                )
            """)
        )

        db.session.commit()

        print("WARNING: Audit log deletion was allowed.")

    except SQLAlchemyError:
        db.session.rollback()

        print("SUCCESS: Audit log deletion blocked.")

    finally:
        db.session.remove()