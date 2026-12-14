"""fecha de creacion de la partida

Revisión: 0003
Anterior: 0002
Creada: 2026-11-26 19:49:12.590745
"""
from alembic import op
import sqlalchemy as sa


revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('proposals', schema=None) as batch_op:
        batch_op.add_column(sa.Column('created_at', sa.DateTime(), nullable=True))
    # Las partidas que ya existían cuentan como creadas hoy: así ninguna caduca
    # por sorpresa en la primera purga tras actualizar.
    op.execute("UPDATE proposals SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL")


def downgrade() -> None:
    with op.batch_alter_table('proposals', schema=None) as batch_op:
        batch_op.drop_column('created_at')

