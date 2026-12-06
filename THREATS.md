# TrustVault – Threat Model

## 1. Overview

TrustVault is a secure document-sharing application designed to protect uploaded files from unauthorized access, modification, and misuse.

The application follows a zero-trust approach: every document access request is authenticated and authorized on the server.

## 2. Assets to Protect

- User account credentials
- Uploaded private documents
- Document-sharing permissions
- User sessions
- Audit logs
- Document integrity hashes

## 3. Potential Threats and Mitigations

| Threat | Risk | Mitigation |
|---|---|---|
| Unauthorized document access | Private files may be exposed | Server-side authentication and authorization checks |
| Password theft | Attackers may access user accounts | Password hashing using Werkzeug |
| Session attacks | Unauthorized session usage | HTTP-only and SameSite session cookies |
| Unauthorized sharing | Documents may be shared without permission | Only document owners can share files |
| Access after revocation | Previously shared users may retain access | Permissions are checked on every request |
| File upload attacks | Malicious or invalid files may be uploaded | Extension and file-content validation |
| File tampering | Stored documents may be modified | SHA-256 integrity verification |
| Audit log tampering | Security events may be manipulated | Hash-chained audit logs and database-level protection |
| Brute-force login attempts | Attackers may guess passwords | Login rate limiting |
| Cross-site request forgery | Unauthorized actions may be submitted | CSRF protection |
| Privilege escalation | Regular users may access administrator features | Role-based access control and server-side admin checks |

## 4. Security Controls

### Authentication
- User passwords are stored as secure password hashes.
- Login is required for protected application features.
- Login attempts are rate-limited.

### Authorization
- Documents are private by default.
- Owners control document sharing and revocation.
- Shared users can only perform their granted permission.
- Access is checked on every document request.
- Administrator routes require administrator privileges.

### File Security
- Uploaded files receive unique server-generated filenames.
- Files are stored outside the public static directory.
- File types and actual content are validated.
- SHA-256 hashes are used to detect file modifications.

### Audit Security
- Important security activities are recorded.
- Audit entries are linked using cryptographic hashes.
- Database triggers prevent ordinary update and deletion operations on audit records.
- Audit-chain verification detects modifications to recorded events.

### Web Security
- CSRF protection is enabled.
- Session cookies use HTTP-only and SameSite settings.
- Login requests are rate-limited.

## 5. Limitations and Future Improvements

- Use HTTPS in production.
- Use a persistent private storage solution for uploaded documents.
- Use a least-privilege database account in production.
- Add multi-factor authentication.
- Add automated security monitoring and alerts.
- Consider external backups and disaster recovery.
- Use a shared rate-limit backend such as Redis for multi-instance deployments.

## 6. Conclusion

TrustVault uses layered security controls to protect user accounts, documents, sharing permissions, and audit records. Its server-side authorization and immediate access revocation are central to its zero-trust security design.