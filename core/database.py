from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from typing import Generator
from core.config import settings
from core.logging_config import logger
from core.exceptions import DatabaseConnectionError

# Configure Engine depending on SQLite vs MySQL
connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
    engine = create_engine(
        settings.DATABASE_URL,
        connect_args=connect_args,
        echo=False
    )
else:
    engine = create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,
        pool_recycle=3600,
        pool_size=10,
        max_overflow=20,
        echo=False
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

_tables_initialized = False

def ensure_tables():
    """Idempotently ensures all database tables exist across serverless/worker invocations."""
    global _tables_initialized
    if not _tables_initialized:
        try:
            import models  # noqa: F401
            Base.metadata.create_all(bind=engine)
            _tables_initialized = True
        except Exception as e:
            logger.warning(f"Database table auto-init notice: {e}")

def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that provides a transactional database session."""
    ensure_tables()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def check_db_connection() -> dict:
    """Verifies that the database is reachable and operational."""
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1")).scalar()
            return {
                "status": "connected",
                "database_type": "sqlite" if settings.DATABASE_URL.startswith("sqlite") else "mysql",
                "result": result
            }
    except Exception as e:
        logger.error(f"Database connection check failed: {str(e)}")
        raise DatabaseConnectionError(
            message=f"Could not connect to {settings.DB_TYPE} database",
            details={"error": str(e), "db_type": settings.DB_TYPE}
        )
