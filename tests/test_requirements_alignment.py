from pathlib import Path

import pytest


REQUIRED_PROJECT_FILES = [
    "main.py",
    "requirements.txt",
    ".env.example",
    "app/database.py",
    "app/config.py",
    "app/models/user.py",
    "app/models/restaurant.py",
    "app/models/menu_item.py",
    "app/models/order.py",
    "app/models/order_item.py",
    "app/schemas/auth.py",
    "app/schemas/user.py",
    "app/schemas/restaurant.py",
    "app/schemas/menu_item.py",
    "app/schemas/order.py",
    "app/schemas/common.py",
    "app/routers/auth.py",
    "app/routers/restaurants.py",
    "app/routers/menu.py",
    "app/routers/orders.py",
    "app/security/jwt.py",
    "app/security/password.py",
    "app/security/dependencies.py",
    "app/exceptions/handlers.py",
    "app/exceptions/custom_exceptions.py",
]


@pytest.mark.parametrize("rel_path", REQUIRED_PROJECT_FILES)
def test_required_files_exist(project_root: Path, rel_path: str):
    assert (project_root / rel_path).exists(), f"Missing required file: {rel_path}"


def test_requirements_txt_has_core_dependencies(project_root: Path):
    req_text = (project_root / "requirements.txt").read_text(encoding="utf-8").lower()
    for dep in [
        "fastapi",
        "sqlalchemy",
        "uvicorn",
        "bcrypt",
        "python-jose",
        "pydantic",
        "pydantic-settings",
        "email-validator",
    ]:
        assert dep in req_text, f"Expected dependency '{dep}' missing from requirements.txt"
