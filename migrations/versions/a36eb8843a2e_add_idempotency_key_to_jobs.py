"""add idempotency key to jobs

Revision ID: a36eb8843a2e
Revises: 9a6ce41ba62d
Create Date: 2026-12-27 07:47:36.275839

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a36eb8843a2e'
down_revision: Union[str, Sequence[str], None] = '9a6ce41ba62d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TABLE jobs ADD COLUMN idempotency_key text")
    op.execute(
        "ALTER TABLE jobs ADD CONSTRAINT jobs_user_id_idempotency_key_key "
        "UNIQUE (user_id, idempotency_key)"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE jobs DROP CONSTRAINT jobs_user_id_idempotency_key_key")
    op.execute("ALTER TABLE jobs DROP COLUMN idempotency_key")