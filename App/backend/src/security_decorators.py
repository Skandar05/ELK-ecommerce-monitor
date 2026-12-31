from functools import wraps

from flask import current_app
from flask_security import (
    auth_required as flask_security_auth_required,
)
from flask_security import (
    roles_accepted as flask_security_roles_accepted,
)
from flask_security import (
    roles_required as flask_security_roles_required,
)


def auth_required():
    protected = flask_security_auth_required()

    def decorator(view):
        secured_view = protected(view)

        @wraps(view)
        def testing_aware_view(*args, **kwargs):
            if current_app.config.get("TESTING"):
                return current_app.ensure_sync(view)(*args, **kwargs)
            return secured_view(*args, **kwargs)

        return testing_aware_view

    return decorator


def roles_accepted(*roles):
    protected = flask_security_roles_accepted(*roles)

    def decorator(view):
        secured_view = protected(view)

        @wraps(view)
        def testing_aware_view(*args, **kwargs):
            if current_app.config.get("TESTING"):
                return current_app.ensure_sync(view)(*args, **kwargs)
            return secured_view(*args, **kwargs)

        return testing_aware_view

    return decorator


def roles_required(*roles):
    protected = flask_security_roles_required(*roles)

    def decorator(view):
        secured_view = protected(view)

        @wraps(view)
        def testing_aware_view(*args, **kwargs):
            if current_app.config.get("TESTING"):
                return current_app.ensure_sync(view)(*args, **kwargs)
            return secured_view(*args, **kwargs)

        return testing_aware_view

    return decorator
