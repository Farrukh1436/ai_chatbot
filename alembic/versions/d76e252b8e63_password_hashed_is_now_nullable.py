"""password_hashed is now nullable

Revision ID: d76e252b8e63
Revises: 7273b974842a
Create Date: 2026-07-18 13:16:16.314947

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'd76e252b8e63'
down_revision: Union[str, Sequence[str], None] = '7273b974842a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column('users', 'password_hash',
                    existing_type=sa.TEXT(),
                    nullable=True)


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column('users', 'password_hash',
                    existing_type=sa.TEXT(),
                    nullable=False)