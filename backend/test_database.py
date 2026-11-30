from database import DATABASE_URL
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.engine import make_url
import models
from database import Base

url = make_url(DATABASE_URL)
test_url = url.set(database="daily_expenses_test")

test_engine = create_engine(
    test_url,
    pool_pre_ping=True
)

TestSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)

def create_test_tables():
    Base.metadata.create_all(bind=test_engine)