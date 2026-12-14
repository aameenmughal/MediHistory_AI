"""add document extraction storage"""

from alembic import op
import sqlalchemy as sa


revision = "11b69e4b32b7"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "medical_documents",
        sa.Column("normalized_data", sa.JSON(), nullable=True),
    )

    op.add_column(
        "medical_documents",
        sa.Column(
            "extraction_status",
            sa.String(length=20),
            server_default="pending",
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("medical_documents", "extraction_status")
    op.drop_column("medical_documents", "normalized_data")