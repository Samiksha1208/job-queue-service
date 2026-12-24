"""create jobs table

Revision ID: e9ea794fd5e9
Revises: 
Create Date: 2026-12-23 22:57:42.721945

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e9ea794fd5e9'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the jobs table."""
    op.execute(
        """
        CREATE TABLE jobs (
            id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            kind       text NOT NULL CHECK (kind IN ('sleep', 'fail')),
            payload    jsonb NOT NULL,
            status     text NOT NULL DEFAULT 'queued'
                       CHECK (status IN ('queued', 'running', 'succeeded',
                                         'failed', 'retrying', 'dead')),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )


def downgrade() -> None:
    """Drop the jobs table."""
    op.execute("DROP TABLE jobs")