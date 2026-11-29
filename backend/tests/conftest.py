import os

os.environ.setdefault("APP_ENV", "development")
os.environ.setdefault("APP_ORIGIN", "http://127.0.0.1:5173")
os.environ.setdefault("APP_SECRET_KEY", "test-only-secret-key-value-with-more-than-thirty-two-characters")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://test:test@127.0.0.1:3306/test")
os.environ.setdefault("TRUSTED_HOSTS", "127.0.0.1,testserver")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app


@pytest.fixture
def database_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    test_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        with test_session() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app, base_url="http://127.0.0.1") as client:
            yield client, test_session
    finally:
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(engine)
        engine.dispose()
