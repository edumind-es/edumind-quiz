"""brujula: seguridad marcada en cada respuesta

Revisión: 0004
Anterior: 0003
Creada: 2026-12-13
"""
from alembic import op
import sqlalchemy as sa


revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Las respuestas anteriores quedan sin semáforo y valen 0 puntos de Brújula
    with op.batch_alter_table('round_questions', schema=None) as batch_op:
        batch_op.add_column(sa.Column('confidence', sa.String(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('round_questions', schema=None) as batch_op:
        batch_op.drop_column('confidence')
