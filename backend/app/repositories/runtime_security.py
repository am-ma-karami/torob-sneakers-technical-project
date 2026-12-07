"""Read-only production admission; migrations must use a separate DDL identity."""
from sqlalchemy import text


def validate_runtime_role(session):
    unsafe = session.scalar(text("""
        SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolbypassrls OR rolreplication
            OR has_database_privilege(current_user, current_database(), 'CREATE')
            OR has_schema_privilege(current_user, current_schema(), 'CREATE')
            OR EXISTS (
                SELECT 1 FROM pg_roles elevated
                WHERE (elevated.rolsuper OR elevated.rolcreatedb OR elevated.rolcreaterole
                       OR elevated.rolbypassrls OR elevated.rolreplication)
                  AND pg_has_role(current_user, elevated.oid, 'MEMBER')
            )
            OR EXISTS (
                SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
                WHERE n.nspname=current_schema() AND c.relkind IN ('r','p','v','m','S')
                  AND pg_has_role(current_user, c.relowner, 'MEMBER')
            )
        FROM pg_roles WHERE rolname=current_user
    """))
    if unsafe is not False:
        raise RuntimeError("production_runtime_database_role_requires_dml_only_permissions")
