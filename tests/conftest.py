
import sys
from pathlib import Path

import pytest

# Add the main TrustVault project folder to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from extensions import db


@pytest.fixture
def app(tmp_path):

    test_database = tmp_path / "test_trustvault.db"
    test_uploads = tmp_path / "test_uploads"

    test_app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret-key",
        "SQLALCHEMY_DATABASE_URI": (
            f"sqlite:///{test_database.as_posix()}"
        ),
        "UPLOAD_FOLDER": test_uploads,
        "WTF_CSRF_ENABLED": False,
        "RATELIMIT_ENABLED": False,
    })

    yield test_app

    with test_app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def runner(app):
    return app.test_cli_runner()
