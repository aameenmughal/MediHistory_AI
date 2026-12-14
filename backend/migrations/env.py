from logging.config import fileConfig
from pathlib import Path
import sys

from alembic import context

# Make the backend package importable for Alembic.
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

# These use the same DATABASE_URL that FastAPI uses.
from app.database import Base, DATABASE_URL, engine

# Import models so Patient and MedicalDocument are registered in Base.metadata.
from app import model

# Keep model classes referenced so Alembic can discover their tables.
_ = (model.Patient, model.MedicalDocument)


config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()