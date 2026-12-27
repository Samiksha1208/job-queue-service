"""add job list index

Revision ID: 7b3dc7b003a3
Revises: a36eb8843a2e
Create Date: 2026-12-27 14:34:41.473746

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7b3dc7b003a3'
down_revision: Union[str, Sequence[str], None] = 'a36eb8843a2e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE INDEX jobs_user_id_id_idx ON jobs (user_id, id)")


def downgrade() -> None:
    op.execute("DROP INDEX jobs_user_id_id_idx")

