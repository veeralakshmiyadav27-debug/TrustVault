
# TrustVault – Zero-Trust Secure Document Vault

TrustVault is a secure document-sharing web application built using Flask and Python. It allows registered users to upload private documents, share them with specific users, control access permissions, and monitor document activities through tamper-evident audit logs.

## Key Features

- User registration and secure login.
- Password hashing using Werkzeug.
- Server-side authentication and session management.
- Private-by-default document uploads.
- Secure document storage using unique filenames.
- Share documents with registered users.
- View-only and download-only permissions.
- Immediate access revocation.
- Owner-controlled document management.
- SHA-256 file integrity verification.
- File type and content validation.
- Tamper-evident audit logs using hash chaining.
- Database-level protection against audit log updates and deletions.
- Role-based access control for administrators.
- Admin dashboard with security monitoring.
- Complete administrative audit history.
- Login rate limiting.
- CSRF protection.
- Automated security and functionality tests.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, Flask |
| Frontend | HTML, CSS |
| Database | SQLite (local development), PostgreSQL (deployment configuration) |
| ORM | Flask-SQLAlchemy |
| Authentication | Flask-Login |
| Password Security | Werkzeug |
| CSRF Protection | Flask-WTF |
| Rate Limiting | Flask-Limiter |
| File Integrity | SHA-256 |
| Testing | Pytest |
| Deployment Server | Gunicorn |

## Project Structure

```text
TrustVault/
│
├── app.py
├── config.py
├── extensions.py
├── models.py
├── audit.py
├── requirements.txt
├── promote_admin.py
├── migrate_roles.py
├── .env
├── .gitignore
│
├── routes/
│   ├── auth.py
│   ├── documents.py
│   ├── audit_views.py
│   └── admin.py
│
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── upload.html
│   ├── my_documents.html
│   ├── shared_documents.html
│   ├── manage_access.html
│   ├── audit_logs.html
│   ├── admin_dashboard.html
│   └── admin_audit_logs.html
│
├── static/
│   └── css/
│       └── style.css
│
├── private_uploads/
│
└── tests/
    ├── conftest.py
    ├── test_auth.py
    ├── test_documents.py
    ├── test_audit.py
    └── test_upload_validation.py
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd TrustVault
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
SECRET_KEY=your-unique-secret-key
DATABASE_URL=sqlite:///trustvault.db
COOKIE_SECURE=False
```

Use a strong, randomly generated secret key. Never commit `.env` to GitHub.

For production, configure PostgreSQL and set `COOKIE_SECURE=True` when HTTPS is enabled.

### 5. Run the application

```bash
python app.py
```

Open:

http://127.0.0.1:5000

## Running Tests

Run the automated test suite:

```bash
pytest -v
```

The current development test suite contains 20 passing tests covering authentication, document access, audit integrity, and upload validation.

## Security Design

### Authentication
- Passwords are stored as secure password hashes.
- Protected routes require authenticated sessions.
- Login attempts are rate-limited.

### Document Access Control
- Documents are private by default.
- Only document owners can manage sharing permissions.
- Recipients can access documents only with active permissions.
- Revoked permissions are checked on the server for every access request.

### File Integrity
- SHA-256 hashes are calculated for uploaded files.
- File hashes are checked before document access.
- Invalid or modified documents are rejected.

### Audit Protection
- Audit events are linked using cryptographic hashes.
- The chain can be verified for integrity.
- Database triggers prevent ordinary update and delete operations on audit records.

### Administrator Security
- Role-based access control separates regular users and administrators.
- Administrative routes require server-side authorization.
- Administrators can monitor platform activity and audit history.

## Current Test Results

**20 automated tests passed successfully.**

Tests cover:
- User registration and login.
- Unauthorized access prevention.
- Document access permissions.
- Audit hash-chain verification.
- Audit log modification and deletion protection.
- File content validation.
- File integrity verification.

## Future Enhancements

- Expiring document-sharing permissions.
- Email notifications for document sharing.
- Multi-factor authentication.
- Enhanced security monitoring.
- Cloud object storage integration.

## Author

Developed as a secure document-sharing solution for the Snovasys Fresher Hiring Challenge 2026.

## License

This project is developed for educational and hiring-challenge purposes.
