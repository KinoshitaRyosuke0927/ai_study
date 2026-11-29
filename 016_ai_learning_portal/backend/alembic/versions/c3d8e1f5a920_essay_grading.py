"""essay grading

Revision ID: c3d8e1f5a920
Revises: b7e2d4f81c35
Create Date: 2026-11-23 23:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'c3d8e1f5a920'
down_revision: Union[str, Sequence[str], None] = 'b7e2d4f81c35'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 自由記述の問題: 採点観点・合格点・文字数の上限
    # (MySQL の JSON 列は既定値を持てないため、NULL 可で追加して空配列で埋めてから NOT NULL にする)
    op.add_column('problems', sa.Column('rubric', sa.JSON(), nullable=True))
    op.execute("UPDATE problems SET rubric = JSON_ARRAY() WHERE rubric IS NULL")
    op.alter_column('problems', 'rubric', existing_type=sa.JSON(), nullable=False)
    op.add_column('problems', sa.Column('pass_score', sa.Integer(), server_default='0', nullable=False))
    op.add_column('problems', sa.Column('max_chars', sa.Integer(), server_default='0', nullable=False))
    # 自由記述の提出: 合計点と、観点ごとの得点・コメント
    op.add_column('submissions', sa.Column('score', sa.Integer(), nullable=True))
    op.add_column('submissions', sa.Column('feedback', sa.JSON(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('submissions', 'feedback')
    op.drop_column('submissions', 'score')
    op.drop_column('problems', 'max_chars')
    op.drop_column('problems', 'pass_score')
    op.drop_column('problems', 'rubric')
