import logging
from collections.abc import Generator, Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

logger = logging.getLogger(__name__)

# Recycle pooled connections so idle ones dropped by the server are not reused.
POOL_RECYCLE_SECONDS = 300


class ModelBase(DeclarativeBase):
    """Parent class of every table model."""


class Database:
    """Owns the engine and hands out sessions.

    Request handlers get a session per request through `getSession`;
    background jobs, which outlive the request, open their own with
    `sessionScope`.
    """

    def __init__(self, url: str):
        self.url = url
        self._engine: Engine | None = None
        self._sessionFactory: sessionmaker[Session] | None = None

    @property
    def engine(self) -> Engine:
        # Created on first use, so importing the app never needs a database.
        if self._engine is None:
            self._engine = create_engine(self.url, pool_pre_ping=True, pool_recycle=POOL_RECYCLE_SECONDS)
        return self._engine

    def newSession(self) -> Session:
        if self._sessionFactory is None:
            self._sessionFactory = sessionmaker(bind=self.engine, expire_on_commit=False)
        return self._sessionFactory()

    def getSession(self) -> Generator[Session]:
        """FastAPI dependency: one session per request, committed at the end."""
        session = self.newSession()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            self._close(session)

    @contextmanager
    def sessionScope(self) -> Iterator[Session]:
        """Session for work outside a request (background tasks, scripts)."""
        session = self.newSession()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            self._close(session)

    @staticmethod
    def _close(session: Session) -> None:
        try:
            session.close()
        except Exception:
            # A failed close (pooled-endpoint glitches) must not turn a
            # completed request into a 500.
            logger.exception("Error closing DB session")


database = Database(settings.database_url)


def getSession() -> Generator[Session]:
    yield from database.getSession()
