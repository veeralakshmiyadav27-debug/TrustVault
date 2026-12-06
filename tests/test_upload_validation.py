
from io import BytesIO
from pathlib import Path

from models import Document


def register_and_login(client):
    client.post(
        "/register",
        data={
            "username": "uploaduser",
            "email": "upload@example.com",
            "password": "TestPassword123",
        },
    )

    client.post(
        "/login",
        data={
            "email": "upload@example.com",
            "password": "TestPassword123",
        },
    )


def test_valid_pdf_upload(client, app):
    register_and_login(client)

    response = client.post(
        "/upload",
        data={
            "document": (
                BytesIO(b"%PDF-1.4\n% TrustVault test PDF"),
                "sample.pdf",
            )
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )

    assert response.status_code == 200

    with app.app_context():
        document = Document.query.filter_by(
            original_filename="sample.pdf"
        ).first()

        assert document is not None
        assert len(document.file_hash) == 64

        stored_file = Path(app.config["UPLOAD_FOLDER"]) / document.stored_filename
        assert stored_file.exists()


def test_fake_pdf_upload_is_rejected(client, app):
    register_and_login(client)

    response = client.post(
        "/upload",
        data={
            "document": (
                BytesIO(b"This is not a real PDF file"),
                "fake.pdf",
            )
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"File content does not match" in response.data

    with app.app_context():
        assert Document.query.filter_by(
            original_filename="fake.pdf"
        ).first() is None

        upload_folder = Path(app.config["UPLOAD_FOLDER"])
        assert list(upload_folder.iterdir()) == []


def test_unsupported_file_extension_is_rejected(client, app):
    register_and_login(client)

    response = client.post(
        "/upload",
        data={
            "document": (
                BytesIO(b"some executable content"),
                "malicious.exe",
            )
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Invalid or unsupported file type" in response.data

    with app.app_context():
        assert Document.query.filter_by(
            original_filename="malicious.exe"
        ).first() is None


def test_empty_pdf_upload_is_rejected(client, app):
    register_and_login(client)

    response = client.post(
        "/upload",
        data={
            "document": (
                BytesIO(b""),
                "empty.pdf",
            )
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )

    assert response.status_code == 200

    with app.app_context():
        assert Document.query.filter_by(
            original_filename="empty.pdf"
        ).first() is None


def test_invalid_docx_archive_is_rejected(client, app):
    register_and_login(client)

    response = client.post(
        "/upload",
        data={
            "document": (
                BytesIO(b"This is not a valid DOCX archive"),
                "fake.docx",
            )
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )

    assert response.status_code == 200

    with app.app_context():
        assert Document.query.filter_by(
            original_filename="fake.docx"
        ).first() is None


def test_modified_file_is_blocked(client, app):
    register_and_login(client)

    client.post(
        "/upload",
        data={
            "document": (
                BytesIO(b"%PDF-1.4\n% Original document"),
                "integrity-test.pdf",
            )
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )

    with app.app_context():
        document = Document.query.filter_by(
            original_filename="integrity-test.pdf"
        ).first()

        assert document is not None

        stored_file = (
            Path(app.config["UPLOAD_FOLDER"]) / document.stored_filename
        )

        stored_file.write_bytes(b"%PDF-1.4\n% Modified document")
        document_id = document.id

    response = client.get(f"/document/{document_id}/view")

    # Verify that the modified document is blocked.
    assert response.status_code == 409
