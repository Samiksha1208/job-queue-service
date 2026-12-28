"""add job retry columns

Revision ID: 0e3e122832ad
Revises: 7b3dc7b003a3
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0e3e122832ad"
down_revision: Union[str, None] = "7b3dc7b003a3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE jobs "
        "ADD COLUMN attempts integer NOT NULL DEFAULT 0 CHECK (attempts >= 0), "
        "ADD COLUMN max_attempts integer NOT NULL DEFAULT 3 CHECK (max_attempts >= 1), "
        "ADD COLUMN run_at timestamptz NOT NULL DEFAULT now(), "
        "ADD COLUMN heartbeat_at timestamptz, "
        "ADD COLUMN claim_token uuid"
    )


def downgrade() -> None:
    op.execute(
        "ALTER TABLE jobs "
        "DROP COLUMN claim_token, "
        "DROP COLUMN heartbeat_at, "
        "DROP COLUMN run_at, "
        "DROP COLUMN max_attempts, "
        "DROP COLUMN attempts"
    )
