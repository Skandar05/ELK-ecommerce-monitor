import os
from pathlib import Path
import sys

from dotenv import load_dotenv
from flask_security import hash_password


BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

load_dotenv(BACKEND_DIR / ".env")

from app import app
from src.security import user_datastore


def create_or_update_user(email, password, role_name):
    if not email or not password:
        return

    user = user_datastore.find_user(email=email)
    if user is None:
        user = user_datastore.create_user(
            email=email,
            username=email,
            password=hash_password(password),
            active=True,
        )
    else:
        user.password = hash_password(password)
        user.active = True
        user_datastore.put(user)

    role = user_datastore.find_role(role_name)
    if role is None:
        role = user_datastore.create_role(name=role_name)
    user_datastore.add_role_to_user(user, role)


with app.app_context():
    for role_name in ("admin", "analyste"):
        if user_datastore.find_role(role_name) is None:
            user_datastore.create_role(name=role_name)

    create_or_update_user(
        os.getenv("AUTH_ADMIN_EMAIL"),
        os.getenv("AUTH_ADMIN_PASSWORD"),
        "admin",
    )
    create_or_update_user(
        os.getenv("AUTH_ANALYST_EMAIL"),
        os.getenv("AUTH_ANALYST_PASSWORD"),
        "analyste",
    )

print("Roles admin/analyste ensured")
