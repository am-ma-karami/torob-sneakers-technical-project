"""Refuse unsafe test targets before any engine, extension or schema mutation."""

from sqlalchemy.engine import make_url


def validate_test_database(url, *, environment, explicit=False):
    target = make_url(url)
    if environment == "production":
        raise ValueError("Tests refuse ENVIRONMENT=production")
    local = target.host in {"localhost", "127.0.0.1", "::1"}
    named_test = (target.database or "").endswith("_test") or (target.database or "").startswith("test_")
    if target.get_backend_name() != "postgresql" or not (local or explicit and named_test):
        raise ValueError("Use loopback development PostgreSQL or an explicit TEST_DATABASE_URL with a test database name")
    return url
