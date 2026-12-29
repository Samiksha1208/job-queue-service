"""index due jobs for claiming

Revision ID: 6521a46654e0
Revises: 0e3e122832ad
"""
from typing import Sequence, Union

from alembic import op

revision: str = "6521a46654e0"
down_revision: Union[str, None] = "0e3e122832ad"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "CREATE INDEX jobs_due_idx ON jobs (run_at, id) "
        "WHERE status IN ('queued', 'retrying')"
    )
    op.execute("DROP INDEX jobs_queued_idx")


def downgrade() -> None:
    op.execute(
        "CREATE INDEX jobs_queued_idx ON jobs (id) WHERE status = 'queued'"
    )
    op.execute("DROP INDEX jobs_due_idx")
