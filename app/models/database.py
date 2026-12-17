import logging

from sqlmodel import Session, SQLModel, create_engine, select
from sqlalchemy import event

from app.config import settings

logger = logging.getLogger(__name__)

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args, pool_pre_ping=True)


@event.listens_for(engine, "connect")
def configure_sqlite_connection(connection, _connection_record) -> None:
    if settings.database_url.startswith("sqlite"):
        cursor = connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def create_db_and_tables() -> None:
    from app.models import tables
    from app.models.tables import ResearchRun, utc_now

    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        interrupted = session.exec(
            select(ResearchRun).where(ResearchRun.status.in_(("queued", "running")))
        ).all()
        for run in interrupted:
            run.status = "failed"
            run.current_step = "Interrupted by server restart"
            run.error_message = (
                "The server stopped before this research run finished. "
                "Start a new run to continue."
            )
            run.completed_at = utc_now()
            session.add(run)
            logger.warning("Marked interrupted research run %s as failed", run.id)
        if interrupted:
            session.commit()


def get_session():
    with Session(engine) as session:
        yield session
