# TrustVault â€“ AI Prompt Documentation

## 1. Purpose

AI tools were used as development assistants during the implementation of TrustVault. They helped with understanding security concepts, debugging errors, improving code quality, and preparing project documentation.

## 2. AI Tools Used

- ChatGPT â€“ Coding assistance, debugging, security explanations, and documentation.

## 3. Prompts and Their Applications

### Prompt 1: Project Architecture

**Prompt:**
Help me design a secure document-sharing application using Flask, SQLAlchemy, and SQLite with user authentication and role-based access control.

**Application:**
Used to understand the project architecture, database models, and application structure.

### Prompt 2: Authentication

**Prompt:**
Implement secure user registration and login using Flask-Login and Werkzeug password hashing.

**Application:**
Used to implement account registration, password verification, and session management.

### Prompt 3: Document Sharing

**Prompt:**
Help implement private document uploads and permission-based sharing with view-only and download-only access.

**Application:**
Used to implement document ownership, sharing permissions, and access management.

### Prompt 4: Immediate Revocation

**Prompt:**
How can I ensure that a user loses access immediately after a document owner revokes permission?

**Application:**
Used to understand and implement server-side permission checks on every document request.

### Prompt 5: File Integrity

**Prompt:**
Implement SHA-256 file integrity verification to detect unauthorized modifications to uploaded documents.

**Application:**
Used to calculate and verify document hashes.

### Prompt 6: Audit Logging

**Prompt:**
Design a tamper-evident audit logging system using SHA-256 hash chaining and database-level protections.

**Application:**
Used to implement audit event creation, hash-chain verification, and database triggers.

### Prompt 7: Security Testing

**Prompt:**
Help create Pytest test cases for authentication, document authorization, upload validation, and audit log protection.

**Application:**
Used to test important security controls and identify implementation issues.

### Prompt 8: Debugging

**Prompt:**
Analyze the application error, identify its root cause, and suggest a secure fix without breaking existing functionality.

**Application:**
Used during debugging and application development.

## 4. Human Review and Validation

AI-generated suggestions were reviewed and tested during implementation. Important security features were validated through application testing, including authentication, permission enforcement, immediate revocation, file integrity verification, and audit log protection.

## 5. Conclusion

AI tools supported the development process, but implementation decisions, code integration, testing, and project validation were performed as part of the development workflow.
