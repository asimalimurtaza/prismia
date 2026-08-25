from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
import os
import dotenv

dotenv.load_dotenv()
POSTGRES_DATABASE_URL = os.getenv("POSTGRES_DATABASE_URL", "sqlite:///./prismia.db")

connect_args = {"check_same_thread": False} if POSTGRES_DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(POSTGRES_DATABASE_URL, connect_args=connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def init_db():
    from models.hr_agent_models import Base
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()