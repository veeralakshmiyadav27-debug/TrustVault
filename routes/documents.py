
import uuid
import hashlib
import zipfile

from pathlib import Path
from datetime import datetime, timezone

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, current_app,
    abort, send_file
)

from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from extensions import db
from models import User, Document, DocumentShare
from audit import create_audit_log


documents_bp = Blueprint("documents", __name__)


ALLOWED_EXTENSIONS = {
    "pdf", "doc", "docx", "txt",
    "png", "jpg", "jpeg", "xlsx"
}


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


def calculate_file_hash(file_path):
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(4096), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


# =========================================
# FILE CONTENT VALIDATION
# =========================================

def validate_file_content(file_path, extension):

    try:
        with open(file_path, "rb") as file:
            header = file.read(1024)

        if not header:
            return False

        # PDF validation
        if extension == "pdf":
            return header.startswith(b"%PDF-")

        # PNG validation
        if extension == "png":
            return header.startswith(
                b"\x89PNG\r\n\x1a\n"
            )

        # JPEG validation
        if extension in ("jpg", "jpeg"):
            return header.startswith(b"\xff\xd8\xff")

        # Microsoft Word legacy DOC validation
        if extension == "doc":
            return header.startswith(
                b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
            )

        # DOCX and XLSX validation
        if extension in ("docx", "xlsx"):

            with zipfile.ZipFile(file_path, "r") as archive:

                names = set(archive.namelist())

                total_uncompressed = sum(
                    item.file_size
                    for item in archive.infolist()
                )

                if total_uncompressed > 50 * 1024 * 1024:
                    return False

                for item in archive.infolist():

                    if item.file_size > 0:
                        if item.file_size / max(
                            item.compress_size, 1
                        ) > 100:
                            return False

                if "[Content_Types].xml" not in names:
                    return False

                if extension == "docx":
                    return (
                        "word/document.xml" in names
                    )

                return (
                    "xl/workbook.xml" in names
                )

        # Plain text validation
        if extension == "txt":

            with open(
                file_path,
                "r",
                encoding="utf-8-sig"
            ) as file:
                content = file.read()

            if not content:
                return False

            if "\x00" in content:
                return False

            return not any(
                ord(character) < 32
                and character not in "\t\n\r\f"
                for character in content
            )

    except (
        OSError,
        UnicodeDecodeError,
        zipfile.BadZipFile,
        KeyError,
        ValueError
    ):
        return False

    return False


# =========================================
# UPLOAD DOCUMENT
# =========================================

@documents_bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload_document():

    if request.method == "POST":

        uploaded_file = request.files.get("document")

        if not uploaded_file or not uploaded_file.filename:
            flash("Please select a document.", "error")
            return redirect(url_for("documents.upload_document"))

        original_filename = secure_filename(
            uploaded_file.filename
        )

        if not original_filename or not allowed_file(original_filename):
            flash("Invalid or unsupported file type.", "error")
            return redirect(url_for("documents.upload_document"))

        extension = original_filename.rsplit(".", 1)[1].lower()

        stored_filename = (
            f"{uuid.uuid4().hex}.{extension}"
        )

        upload_folder = Path(
            current_app.config["UPLOAD_FOLDER"]
        ).resolve()

        upload_folder.mkdir(
            parents=True,
            exist_ok=True
        )

        file_path = upload_folder / stored_filename

        try:

            uploaded_file.save(str(file_path))

            # Validate actual file content, not just extension.
            if not validate_file_content(
                file_path,
                extension
            ):
                file_path.unlink(missing_ok=True)

                flash(
                    "File content does not match the selected file type.",
                    "error"
                )

                return redirect(
                    url_for("documents.upload_document")
                )

            file_hash = calculate_file_hash(file_path)

            document = Document(
                owner_id=current_user.id,
                original_filename=original_filename,
                stored_filename=stored_filename,
                file_hash=file_hash
            )

            db.session.add(document)
            db.session.flush()

            create_audit_log(
                actor_id=current_user.id,
                action="UPLOAD",
                document_id=document.id,
                details=f"Uploaded: {original_filename}"
            )

            db.session.commit()

            flash(
                "Document uploaded successfully!",
                "success"
            )

            return redirect(
                url_for("documents.my_documents")
            )

        except Exception:

            db.session.rollback()

            if file_path.exists():
                file_path.unlink()

            current_app.logger.exception(
                "Upload failed."
            )

            flash(
                "Upload failed. Please try again.",
                "error"
            )

    return render_template("upload.html")


# =========================================
# MY DOCUMENTS
# =========================================

@documents_bp.route("/my-documents")
@login_required
def my_documents():

    documents = Document.query.filter_by(
        owner_id=current_user.id
    ).order_by(
        Document.uploaded_at.desc()
    ).all()

    shares = DocumentShare.query.join(
        Document,
        DocumentShare.document_id == Document.id
    ).filter(
        Document.owner_id == current_user.id,
        DocumentShare.is_active.is_(True)
    ).all()

    shares_by_document = {}

    for share in shares:

        shares_by_document.setdefault(
            share.document_id, []
        ).append(share)

    return render_template(
        "my_documents.html",
        documents=documents,
        shares_by_document=shares_by_document
    )


# =========================================
# SHARED WITH ME
# =========================================

@documents_bp.route("/shared-with-me")
@login_required
def shared_documents():

    shared_records = DocumentShare.query.filter_by(
        shared_with_id=current_user.id,
        is_active=True
    ).all()

    shared_documents = []

    for share in shared_records:

        document = db.session.get(
            Document,
            share.document_id
        )

        if document:

            shared_documents.append({
                "document": document,
                "permission": share.permission,
                "shared_at": share.shared_at
            })

    return render_template(
        "shared_documents.html",
        shared_documents=shared_documents
    )


# =========================================
# SHARE DOCUMENT
# =========================================

@documents_bp.route(
    "/share/<int:document_id>",
    methods=["GET", "POST"]
)
@login_required
def share_document(document_id):

    document = db.session.get(
        Document,
        document_id
    )

    if not document or document.owner_id != current_user.id:
        abort(404)

    if request.method == "POST":

        recipient_email = request.form.get(
            "recipient_email", ""
        ).strip().lower()

        permission = request.form.get(
            "permission", ""
        ).strip().lower()

        if not recipient_email:
            flash(
                "Please enter recipient email.",
                "error"
            )

            return redirect(
                url_for(
                    "documents.share_document",
                    document_id=document.id
                )
            )

        if permission not in ("view", "download"):
            flash("Invalid permission.", "error")

            return redirect(
                url_for(
                    "documents.share_document",
                    document_id=document.id
                )
            )

        recipient = User.query.filter_by(
            email=recipient_email
        ).first()

        if not recipient:
            flash(
                "Registered user not found.",
                "error"
            )

            return redirect(
                url_for(
                    "documents.share_document",
                    document_id=document.id
                )
            )

        if recipient.id == current_user.id:
            flash(
                "You cannot share with yourself.",
                "error"
            )

            return redirect(
                url_for(
                    "documents.share_document",
                    document_id=document.id
                )
            )

        existing_share = DocumentShare.query.filter_by(
            document_id=document.id,
            shared_with_id=recipient.id
        ).first()

        try:

            if existing_share:

                existing_share.permission = permission
                existing_share.is_active = True
                existing_share.shared_at = datetime.now(
                    timezone.utc
                )
                existing_share.revoked_at = None

            else:

                db.session.add(
                    DocumentShare(
                        document_id=document.id,
                        shared_with_id=recipient.id,
                        permission=permission,
                        is_active=True
                    )
                )

            db.session.flush()

            create_audit_log(
                actor_id=current_user.id,
                action="SHARE",
                document_id=document.id,
                details=(
                    f"Shared with {recipient.email}: {permission}"
                )
            )

            db.session.commit()

            flash(
                "Document shared successfully!",
                "success"
            )

            return redirect(
                url_for("documents.manage_access")
            )

        except Exception:

            db.session.rollback()

            current_app.logger.exception(
                "Sharing failed."
            )

            flash(
                "Unable to share document.",
                "error"
            )

    return render_template(
        "share_document.html",
        document=document
    )


# =========================================
# MANAGE ACCESS
# =========================================

@documents_bp.route("/manage-access")
@login_required
def manage_access():

    shares = (
        db.session.query(
            DocumentShare,
            Document,
            User
        )
        .join(
            Document,
            DocumentShare.document_id == Document.id
        )
        .join(
            User,
            DocumentShare.shared_with_id == User.id
        )
        .filter(
            Document.owner_id == current_user.id
        )
        .order_by(
            DocumentShare.shared_at.desc()
        )
        .all()
    )

    access_records = []

    for share, document, recipient in shares:

        access_records.append({
            "share": share,
            "document": document,
            "recipient": recipient
        })

    return render_template(
        "manage_access.html",
        shares=access_records
    )


# =========================================
# REVOKE DOCUMENT ACCESS
# =========================================

@documents_bp.route(
    "/revoke/<int:share_id>",
    methods=["POST"]
)
@login_required
def revoke_access(share_id):

    share = db.session.get(
        DocumentShare,
        share_id
    )

    if not share:
        abort(404)

    document = db.session.get(
        Document,
        share.document_id
    )

    if not document or document.owner_id != current_user.id:
        abort(404)

    if not share.is_active:

        flash(
            "Access has already been revoked.",
            "error"
        )

        return redirect(
            url_for("documents.manage_access")
        )

    try:

        share.is_active = False
        share.revoked_at = datetime.now(timezone.utc)

        db.session.flush()

        create_audit_log(
            actor_id=current_user.id,
            action="REVOKE",
            document_id=document.id,
            details=(
                f"Revoked access for user ID {share.shared_with_id}"
            )
        )

        db.session.commit()

        flash(
            "Document access revoked successfully.",
            "success"
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Access revocation failed."
        )

        flash(
            "Unable to revoke access.",
            "error"
        )

    return redirect(
        url_for("documents.manage_access")
    )


# =========================================
# DELETE DOCUMENT
# =========================================

@documents_bp.route(
    "/delete/<int:document_id>",
    methods=["POST"]
)
@login_required
def delete_document(document_id):

    document = db.session.get(
        Document,
        document_id
    )

    if not document or document.owner_id != current_user.id:
        abort(404)

    upload_folder = Path(
        current_app.config["UPLOAD_FOLDER"]
    ).resolve()

    file_path = (
        upload_folder / document.stored_filename
    ).resolve()

    if file_path.parent != upload_folder:
        abort(404)

    try:

        create_audit_log(
            actor_id=current_user.id,
            action="DELETE",
            document_id=document.id,
            details=(
                f"Deleted document: {document.original_filename}"
            )
        )

        DocumentShare.query.filter_by(
            document_id=document.id
        ).delete(
            synchronize_session=False
        )

        db.session.delete(document)
        db.session.commit()

        if file_path.is_file():

            try:
                file_path.unlink()

            except OSError:

                current_app.logger.exception(
                    "Document file cleanup failed for ID %s",
                    document_id
                )

        flash(
            "Document deleted successfully.",
            "success"
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Document deletion failed."
        )

        flash(
            "Unable to delete document.",
            "error"
        )

    return redirect(
        url_for("documents.my_documents")
    )


# =========================================
# SECURE DOCUMENT ACCESS
# =========================================

def access_document(document_id, access_type):

    document = db.session.get(
        Document,
        document_id
    )

    if not document:
        abort(404)

    if document.owner_id == current_user.id:

        permission = "owner"

    else:

        share = DocumentShare.query.filter_by(
            document_id=document.id,
            shared_with_id=current_user.id,
            is_active=True
        ).first()

        if not share:
            abort(403)

        permission = share.permission

    if permission != "owner" and permission != access_type:
        abort(403)

    upload_folder = Path(
        current_app.config["UPLOAD_FOLDER"]
    ).resolve()

    file_path = (
        upload_folder / document.stored_filename
    ).resolve()

    if file_path.parent != upload_folder:
        abort(404)

    if not file_path.is_file():
        abort(404)

    actual_hash = calculate_file_hash(file_path)

    if actual_hash != document.file_hash:

        current_app.logger.error(
            "Document integrity check failed for ID %s",
            document.id
        )

        abort(409)

    try:

        create_audit_log(
            actor_id=current_user.id,
            action=access_type.upper(),
            document_id=document.id,
            details=(
                f"Document {access_type} by {current_user.email}"
            )
        )

        db.session.commit()

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Access audit failed."
        )

        abort(500)

    return send_file(
        file_path,
        as_attachment=(access_type == "download"),
        download_name=document.original_filename,
        conditional=True
    )


# =========================================
# VIEW DOCUMENT
# =========================================

@documents_bp.route(
    "/document/<int:document_id>/view"
)
@login_required
def view_document(document_id):

    return access_document(
        document_id,
        "view"
    )


# =========================================
# DOWNLOAD DOCUMENT
# =========================================

@documents_bp.route(
    "/document/<int:document_id>/download"
)
@login_required
def download_document(document_id):

    return access_document(
        document_id,
        "download"
    )
