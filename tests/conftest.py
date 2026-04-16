from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.routes.profiles import get_profiles_service
from app.core.database import Base, get_db
from app.services.classifier import ClassificationPayload, ExternalClassifier
from app.services.profiles import ProfilesService


class StubClassifier(ExternalClassifier):
    async def classify_name(self, name: str) -> ClassificationPayload:
        if name == "ella":
            return ClassificationPayload(
                gender="female",
                gender_probability=0.99,
                sample_size=1234,
                age=46,
                age_group="adult",
                country_id="DRC",
                country_probability=0.85,
            )
        if name == "emmanuel":
            return ClassificationPayload(
                gender="male",
                gender_probability=0.99,
                sample_size=1234,
                age=25,
                age_group="adult",
                country_id="NG",
                country_probability=0.85,
            )
        if name == "sarah":
            return ClassificationPayload(
                gender="female",
                gender_probability=0.93,
                sample_size=987,
                age=28,
                age_group="adult",
                country_id="US",
                country_probability=0.73,
            )

        return ClassificationPayload(
            gender="male",
            gender_probability=0.8,
            sample_size=50,
            age=12,
            age_group="child",
            country_id="GH",
            country_probability=0.6,
        )


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    from app.main import app

    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, class_=Session)

    Base.metadata.create_all(bind=engine)

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    def service_override() -> Generator[ProfilesService, None, None]:
        db = TestingSessionLocal()
        try:
            yield ProfilesService(db=db, classifier=StubClassifier())
        finally:
            db.close()

    app.dependency_overrides[get_profiles_service] = service_override

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
