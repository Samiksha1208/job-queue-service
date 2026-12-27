"""require job owner

Revision ID: 9a6ce41ba62d
Revises: 0a39099fc2fa
Create Date: 2026-12-27 07:34:41.554263

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9a6ce41ba62d'
down_revision: Union[str, Sequence[str], None] = '0a39099fc2fa'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TABLE jobs ALTER COLUMN user_id SET NOT NULL")


def downgrade() -> None:
    op.execute("ALTER TABLE jobs ALTER COLUMN user_id DROP NOT NULL")