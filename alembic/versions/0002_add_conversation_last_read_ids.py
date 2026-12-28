"""Add last-read message IDs to conversations

Each side of a conversation keeps the ID of the last message they read, so the
chat list can show which conversations are unread. NULL means nothing read yet.

Revision ID: 0002
Revises: 0001
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0002"
down_revision: Union[str, Sequence[str], None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE conversations
            ADD COLUMN founder_last_read_id BIGINT,
            ADD COLUMN claimant_last_read_id BIGINT
    """)


def downgrade() -> None:
    op.execute("""
        ALTER TABLE conversations
            DROP COLUMN founder_last_read_id,
            DROP COLUMN claimant_last_read_id
    """)
