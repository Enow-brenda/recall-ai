"""Test setup: a dedicated database, migrated and seeded once per run.

Needs a PostgreSQL with pgvector. Point TEST_DATABASE_URL at it, e.g. the
throwaway container from the README:
    podman run -d -p 55432:5432 -e POSTGRES_PASSWORD=recall -e POSTGRES_USER=recall pgvector/pgvector:pg17
The `recall_tests` database is dropped and recreated on every run.
"""
import os

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://recall:recall@127.0.0.1:55432/recall_tests"
)
# Must be set before anything imports app.core.config.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["JWT_SECRET"] = "test-secret-key-that-is-long-enough-0123456789"
os.environ["PUBLIC_URL"] = "http://testserver"
os.environ["GEMINI_API_KEY"] = ""
os.environ["OPENROUTER_API_KEY"] = ""

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

import app.core.modelsRegistry  # noqa: E402,F401
from app.core.database import database  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.accounts.repositories.providerRepository import ProviderRepository  # noqa: E402
from app.modules.users.repositories.planRepository import PlanRepository  # noqa: E402
from scripts.seedProviders import seedPlans, seedProviders  # noqa: E402

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER_DATA_TABLES = ["tester_requests", "push_subscriptions", "llm_usage", "telegram_links", "unsubscribes", "jobs", "chat_uploads", "messages", "conversations", "links", "attachments", "emails", "connected_accounts", "users"]


def recreateDatabase(url: str) -> None:
    target = make_url(url)
    admin = create_engine(target.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{target.database}" WITH (FORCE)'))
        connection.execute(text(f'CREATE DATABASE "{target.database}"'))
    admin.dispose()


@pytest.fixture(scope="session", autouse=True)
def testDatabase():
    recreateDatabase(TEST_DATABASE_URL)
    config = Config(os.path.join(PROJECT_ROOT, "alembic.ini"))
    config.set_main_option("script_location", os.path.join(PROJECT_ROOT, "alembic"))
    command.upgrade(config, "head")
    with database.sessionScope() as session:
        seedProviders(ProviderRepository(session))
        seedPlans(PlanRepository(session))
    yield
    database.engine.dispose()


@pytest.fixture(autouse=True)
def cleanUserData():
    """Every test starts with no users, accounts, emails or conversations."""
    yield
    with database.engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {', '.join(USER_DATA_TABLES)} CASCADE"))


@pytest.fixture(autouse=True)
def fakeEmbeddings(monkeypatch):
    """No Gemini calls in tests: every non-empty text embeds to the same vector."""
    from app.modules.mail.services.embeddingService import EmbeddingService
    from tests.support import FAKE_VECTOR

    def embedTexts(self, texts, task=None):
        return [list(FAKE_VECTOR) if text and text.strip() else None for text in texts]

    monkeypatch.setattr(EmbeddingService, "embedTexts", embedTexts)


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
