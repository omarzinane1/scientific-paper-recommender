"""Prepare full-scale scientific catalog.

Revision ID: 0003_full_catalog
Revises: 0002_catalog
"""

import sqlalchemy as sa
from alembic import op

revision = "0003_full_catalog"
down_revision = "0002_catalog"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "papers",
        "published_at",
        existing_type=sa.Date(),
        nullable=True,
    )

    op.alter_column(
        "onboarding_sessions",
        "model_version",
        existing_type=sa.String(32),
        type_=sa.String(128),
        existing_nullable=False,
    )


def downgrade() -> None:
    raise RuntimeError(
        "Manual migration required to preserve catalog data."
    )
