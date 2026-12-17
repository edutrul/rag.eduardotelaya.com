"""The PostgreSQL connection pool and its sessions."""

from sqlalchemy import create_engine, make_url
from sqlalchemy.orm import sessionmaker

from app.config import settings

engine = create_engine(
    make_url(settings.database_url).set(drivername="postgresql+psycopg"),
    pool_pre_ping=True,  # Replace connections that were closed while they were idle.
    connect_args={"connect_timeout": 5},
)
Session = sessionmaker(engine)
