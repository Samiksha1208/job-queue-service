"""add user id to jobs

Revision ID: 0a39099fc2fa
Revises: bb3944b705e3
Create Date: 2026-12-26 21:57:11.004724

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0a39099fc2fa'
down_revision: Union[str, Sequence[str], None] = 'bb3944b705e3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TABLE jobs ADD COLUMN user_id bigint REFERENCES users (id)")


def downgrade() -> None:
    op.execute("ALTER TABLE jobs DROP COLUMN user_id")

