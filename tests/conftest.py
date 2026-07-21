import os
os.environ["JWT_SECRET_KEY"] = "dev-secret-key-for-testing"
os.environ["JWT_ALGORITHM"] = "HS256"

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Resolve project path relative to tests/
PROJECT_ROOT = Path(__file__).resolve().parent.parent
APP_ROOT = PROJECT_ROOT / "output" / "swiggy-demo-api"
sys.path.insert(0, str(APP_ROOT))

from app.config import Settings, settings
from app.database import Base, get_db
from app.models import menu_item as menu_item_model
from app.models import order as order_model
from app.models import order_item as order_item_model
from app.models import restaurant as restaurant_model
from app.models import user as user_model
from main import app


@pytest.fixture(autouse=True)
def clear_settings_cache():
    # Required fixture when settings object is present.
    # Re-instantiates settings from current env for each test isolation.
    from app import config as config_module

    config_module.settings = Settings()
    yield


@pytest.fixture
def db_session(tmp_path):
    db_file = tmp_path / "test.db"
    database_url = f"sqlite:///{db_file}"
    engine = create_engine(database_url, connect_args={"check_same_thread": False}, future=True)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
            db_session.commit()
        except Exception:
            db_session.rollback()
            raise

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def token_factory(client):
    def _create_token(role="customer", email=None, password="Password123!", full_name="Test User"):
        if email is None:
            email = f"{role}_{full_name.replace(' ', '_').lower()}@example.com"

        reg_payload = {
            "email": email,
            "password": password,
            "full_name": full_name,
            "role": role,
        }
        reg_res = client.post("/auth/register", json=reg_payload)
        assert reg_res.status_code in (201, 409)

        login_res = client.post("/auth/login", json={"email": email, "password": password})
        assert login_res.status_code == 200
        body = login_res.json()
        assert "access_token" in body
        return body["access_token"], email

    return _create_token


@pytest.fixture
def model_refs():
    return {
        "User": user_model.User,
        "Restaurant": restaurant_model.Restaurant,
        "MenuItem": menu_item_model.MenuItem,
        "Order": order_model.Order,
        "OrderItem": order_item_model.OrderItem,
    }
