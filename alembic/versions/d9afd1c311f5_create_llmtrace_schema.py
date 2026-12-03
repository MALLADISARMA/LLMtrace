"""create llmtrace schema

Revision ID: d9afd1c311f5
Revises: 
Create Date: 2026-12-03 18:46:56.813114
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = 'd9afd1c311f5'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    from backend.database import Base
    import backend.models  # noqa: F401
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    from backend.database import Base
    import backend.models  # noqa: F401
    Base.metadata.drop_all(bind=bind)
