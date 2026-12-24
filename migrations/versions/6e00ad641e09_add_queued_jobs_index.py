"""add queued jobs index

Revision ID: 6e00ad641e09
Revises: e9ea794fd5e9
Create Date: 2026-12-24 09:49:05.509893

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6e00ad641e09'
down_revision: Union[str, Sequence[str], None] = 'e9ea794fd5e9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Index queued jobs by id."""
    op.execute(
        "CREATE INDEX jobs_queued_idx ON jobs (id) WHERE status = 'queued'"
    )


def downgrade() -> None:
    """Drop the queued jobs index."""
    op.execute("DROP INDEX jobs_queued_idx")