"""comodines y tiempo: pista del autor, 50/50 y tiempo opcional por pregunta

Revisión: 0006
Anterior: 0005
Creada: 2026-12-14
"""
from alembic import op
import sqlalchemy as sa


revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Pista opcional: las preguntas anteriores quedan sin pista
    with op.batch_alter_table('question_proposals', schema=None) as batch_op:
        batch_op.add_column(sa.Column('hint', sa.Text(), nullable=True))
    with op.batch_alter_table('questions', schema=None) as batch_op:
        batch_op.add_column(sa.Column('hint', sa.Text(), nullable=True))
    # Sin tiempo en las partidas existentes
    with op.batch_alter_table('proposals', schema=None) as batch_op:
        batch_op.add_column(sa.Column('seconds_per_question', sa.Integer(), nullable=False, server_default='0'))
    with op.batch_alter_table('round_questions', schema=None) as batch_op:
        batch_op.add_column(sa.Column('shown_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('fifty_removed', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('hint_used', sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    with op.batch_alter_table('round_questions', schema=None) as batch_op:
        batch_op.drop_column('hint_used')
        batch_op.drop_column('fifty_removed')
        batch_op.drop_column('shown_at')
    with op.batch_alter_table('proposals', schema=None) as batch_op:
        batch_op.drop_column('seconds_per_question')
    with op.batch_alter_table('questions', schema=None) as batch_op:
        batch_op.drop_column('hint')
    with op.batch_alter_table('question_proposals', schema=None) as batch_op:
        batch_op.drop_column('hint')
