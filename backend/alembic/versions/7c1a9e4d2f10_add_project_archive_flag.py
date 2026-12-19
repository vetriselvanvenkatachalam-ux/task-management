"""add project archive flag
Revision ID: 7c1a9e4d2f10
Revises: 0e4083f25eb4
"""
from alembic import op
import sqlalchemy as sa
revision = "7c1a9e4d2f10"
down_revision = "0e4083f25eb4"
branch_labels = None
depends_on = None
def upgrade():
    op.add_column("projects", sa.Column("is_archived", sa.Boolean(), nullable=False, server_default=sa.false()))
def downgrade():
    op.drop_column("projects", "is_archived")
