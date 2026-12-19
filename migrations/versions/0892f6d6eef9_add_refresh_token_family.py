"""add refresh token family

Revision ID: 0892f6d6eef9
Revises: af5ff7a6429d
Create Date: 2026-12-18 17:03:44.975480
"""

from typing import Sequence, Union
from uuid import uuid4

from alembic import op
import sqlalchemy as sa


# Revision identifiers
revision: str = "0892f6d6eef9"
down_revision: Union[str, Sequence[str], None] = "af5ff7a6429d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    # Step 1: Add family_id allowing NULL temporarily
    op.add_column(
        "refresh_tokens",
        sa.Column(
            "family_id",
            sa.Uuid(),
            nullable=True
        )
    )

    # Step 2: Assign UUIDs to existing refresh tokens
    connection = op.get_bind()

    existing_tokens = connection.execute(
        sa.text("SELECT id FROM refresh_tokens")
    ).fetchall()

    for token in existing_tokens:
        connection.execute(
            sa.text("""
                UPDATE refresh_tokens
                SET family_id = :family_id
                WHERE id = :token_id
            """),
            {
                "family_id": uuid4(),
                "token_id": token.id
            }
        )

    # Step 3: Make family_id NOT NULL
    op.alter_column(
        "refresh_tokens",
        "family_id",
        existing_type=sa.Uuid(),
        nullable=False
    )

    # Step 4: Create index
    op.create_index(
        op.f("ix_refresh_tokens_family_id"),
        "refresh_tokens",
        ["family_id"],
        unique=False
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_index(
        op.f("ix_refresh_tokens_family_id"),
        table_name="refresh_tokens"
    )

    op.drop_column(
        "refresh_tokens",
        "family_id"
    )