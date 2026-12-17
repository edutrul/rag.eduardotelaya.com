"""Connect Alembic to the app's database and models."""

from alembic import context

from app.persistence.database import engine
from app.persistence.models import Base

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
