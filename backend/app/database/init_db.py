"""
Database schema initialization utility.

Creates all database tables defined in SQLAlchemy models.
Can be executed directly:
    python backend/app/database/init_db.py
    python backend/app/database/init_db.py --url sqlite:///dev.db
    or
    python -m app.database.init_db
"""

import argparse
import logging
import sys
from pathlib import Path
from sqlalchemy import Engine, create_engine

# Ensure backend directory is in sys.path when executed directly
_backend_dir = str(Path(__file__).resolve().parent.parent.parent)
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

from app.database.base import Base  # noqa: E402
from app.database.session import engine as default_engine  # noqa: E402
# Explicitly import all models so they register on Base.metadata
from app.models.bank import Bank  # noqa: F401, E402
from app.models.exposure import Exposure  # noqa: F401, E402

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_tables(db_engine: Engine = default_engine) -> None:
    """Create all tables in the target database."""
    logger.info("Connecting to target database and creating tables...")
    Base.metadata.create_all(bind=db_engine)
    logger.info("Database tables created successfully: %s", list(Base.metadata.tables.keys()))


def drop_tables(db_engine: Engine = default_engine) -> None:
    """Drop all tables in the target database (caution: destructive)."""
    logger.warning("Dropping all database tables...")
    Base.metadata.drop_all(bind=db_engine)
    logger.info("All database tables dropped.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initialize database schema.")
    parser.add_argument(
        "--url",
        type=str,
        default=None,
        help="Optional database URL override (e.g. sqlite:///dev.db or postgresql://...)",
    )
    parser.add_argument(
        "--drop",
        action="store_true",
        help="Drop existing tables before recreating",
    )
    args = parser.parse_args()

    target_engine = create_engine(args.url) if args.url else default_engine

    try:
        if args.drop:
            drop_tables(target_engine)
        create_tables(target_engine)
    except Exception as exc:
        logger.error("Database initialization failed: %s", exc)
        sys.exit(1)
