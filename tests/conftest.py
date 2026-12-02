import os
import sys
import tempfile
from pathlib import Path

import pytest

SRC_DIR = Path(__file__).resolve().parents[1]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

_TEST_ROOT = Path(tempfile.mkdtemp(prefix="citation_parser_tests_"))
os.environ["DATABASE_PATH"] = str(_TEST_ROOT / "test_citations.db")
os.environ["PDF_STORAGE_PATH"] = str(_TEST_ROOT / "pdfs_received")
os.environ["API_AUTH_TOKEN"] = "test-api-token"
os.environ["FLASK_SECRET_KEY"] = "test-flask-secret"
os.environ["ALLOWED_TELEGRAM_USER_IDS"] = "12345"
os.environ["TELEGRAM_BOT_TOKEN"] = "123456:TEST_TOKEN"

import backend  # noqa: E402


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("API_AUTH_TOKEN", "test-api-token")
    monkeypatch.setenv("ALLOWED_ORIGINS", "http://localhost:5757,http://127.0.0.1:5757")
    backend.app.config["TESTING"] = True
    backend.app.config["API_AUTH_TOKEN"] = "test-api-token"
    backend.init_db()
    with backend.app.app_context():
        backend.Citation.query.delete()
        backend.LegalProvision.query.delete()
        backend.db.session.commit()
    with backend.app.test_client() as test_client:
        yield test_client
    with backend.app.app_context():
        backend.Citation.query.delete()
        backend.LegalProvision.query.delete()
        backend.db.session.commit()


@pytest.fixture()
def auth_headers():
    return {"Authorization": "Bearer test-api-token"}
