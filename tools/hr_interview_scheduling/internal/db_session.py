"""
DB session context manager for stable database handling.
Use `with db_session() as db:` to get a SQLAlchemy Session that will
always be closed after use. Prefer this over calling `next(get_db())`.
"""
from contextlib import contextmanager
from databases.postgres import SessionLocal


@contextmanager
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        try:
            db.close()
        except Exception:
            pass

