from alembic import context
from app.db.session import Base, engine
from app.models import (
    admin,  # noqa: F401
    advisor,  # noqa: F401
    ai,  # noqa: F401
    catalog,  # noqa: F401
    embeddings,  # noqa: F401
    evaluations,  # noqa: F401
    observability,  # noqa: F401
)
from sqlalchemy import text

if context.is_offline_mode():
    context.configure(url=str(engine.url), target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    supplied_connection = context.config.attributes.get("connection")
    if supplied_connection is not None:
        context.configure(
            connection=supplied_connection,
            target_metadata=Base.metadata,
            version_table_schema=supplied_connection.scalar(text("SELECT current_schema()")),
        )
        with context.begin_transaction():
            context.run_migrations()
    else:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=Base.metadata)
            with context.begin_transaction():
                context.run_migrations()
