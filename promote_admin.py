
from app import app
from extensions import db
from models import User
from audit import create_audit_log


with app.app_context():
    email = input("Enter the registered email to promote: ").strip().lower()

    user = User.query.filter_by(email=email).first()

    if user is None:
        print("ERROR: No account found with that email.")

    elif user.is_admin:
        print("INFO: This account is already an administrator.")

    else:
        print(f"\nAccount found: {user.username} ({user.email})")
        confirmation = input("Type PROMOTE to confirm: ").strip()

        if confirmation == "PROMOTE":
            try:
                user.role = "admin"

                create_audit_log(
                    actor_id=None,
                    action="ADMIN_ROLE_GRANTED",
                    document_id=None,
                    details=f"Administrator role granted to user ID {user.id}."
                )

                db.session.commit()

                print("\nSUCCESS: Account promoted to administrator.")

            except Exception:
                db.session.rollback()
                print("ERROR: Promotion failed. No changes were saved.")
                raise

        else:
            print("Promotion cancelled.")
