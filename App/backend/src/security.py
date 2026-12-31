import os
from datetime import timedelta

import mongoengine
from flask_security import (
    MongoEngineUserDatastore,
    RoleMixin,
    Security,
    UserMixin,
)


class Role(mongoengine.Document, RoleMixin):
    name = mongoengine.StringField(max_length=80, unique=True)
    description = mongoengine.StringField(max_length=255)


class User(mongoengine.Document, UserMixin):
    email = mongoengine.StringField(max_length=255, unique=True)
    username = mongoengine.StringField(max_length=255, unique=True)
    password = mongoengine.StringField(max_length=255)
    active = mongoengine.BooleanField(default=True)
    fs_uniquifier = mongoengine.StringField(max_length=64, unique=True)
    roles = mongoengine.ListField(mongoengine.ReferenceField(Role), default=list)

    def get_security_payload(self):
        return {
            "email": self.email,
            "roles": [role.name for role in self.roles],
        }


user_datastore = MongoEngineUserDatastore(mongoengine.connection, User, Role)


def configure_security(app):
    mongo_url = os.getenv("MONGO_URI") or os.getenv("MONGO_URL")
    if not mongo_url:
        raise RuntimeError("MONGO_URI or MONGO_URL is not configured")

    mongoengine.connect(
        host=mongo_url,
        username=os.getenv("MONGO_USERNAME") or None,
        password=os.getenv("MONGO_PASSWORD") or None,
        authentication_source=os.getenv("MONGO_AUTH_SOURCE", "admin"),
        alias="default",
    )

    app.config.update(
        SECRET_KEY=os.getenv("FLASK_SECRET_KEY")
        or os.getenv("SECRET_KEY")
        or "development-only-secret-key",
        SECURITY_PASSWORD_HASH="pbkdf2_sha512",
        SECURITY_PASSWORD_SALT=os.getenv("SECURITY_PASSWORD_SALT")
        or "development-only-password-salt",
        SECURITY_TOKEN_AUTHENTICATION_HEADER="Authentication-Token",
        SECURITY_TOKEN_MAX_AGE=timedelta(hours=8),
        SECURITY_REGISTERABLE=False,
        SECURITY_RECOVERABLE=False,
        SECURITY_CONFIRMABLE=False,
        SECURITY_CHANGEABLE=False,
        SECURITY_JSONIFY=True,
        SECURITY_BACKWARDS_COMPAT_AUTH_TOKEN=True,
        WTF_CSRF_ENABLED=False,
    )

    security = Security(app, user_datastore)
    app.extensions["security"] = security
    return security
