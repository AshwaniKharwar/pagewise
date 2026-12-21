from alembic import context
from sqlalchemy import create_engine

from app.db import url

with create_engine(url).begin() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
