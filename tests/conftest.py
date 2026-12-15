import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Ensure python_backend is on sys.path
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import init_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    init_db()


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client
