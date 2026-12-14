"""valoraciones: cómo le ha parecido cada pregunta al equipo que la responde

Revisión: 0005
Anterior: 0004
Creada: 2026-12-14
"""
from alembic import op
import sqlalchemy as sa


revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Las respuestas anteriores quedan sin valorar
    with op.batch_alter_table('round_questions', schema=None) as batch_op:
        batch_op.add_column(sa.Column('rating', sa.String(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('round_questions', schema=None) as batch_op:
        batch_op.drop_column('rating')
