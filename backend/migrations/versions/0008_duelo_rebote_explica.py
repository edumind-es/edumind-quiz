"""tablero: casillas de Duelo, Rebote y Explica

Revisión: 0008
Anterior: 0007
Creada: 2026-12-15
"""
from alembic import op
import sqlalchemy as sa


revision = '0008'
down_revision = '0007'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('board_turns', schema=None) as batch_op:
        batch_op.add_column(sa.Column('duel_pending', sa.Boolean(), server_default=sa.text('0'), nullable=False))

    op.create_table('board_duels',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('board_id', sa.Integer(), nullable=False),
    sa.Column('session', sa.Integer(), nullable=False),
    sa.Column('challenger_team_id', sa.Integer(), nullable=False),
    sa.Column('rival_team_id', sa.Integer(), nullable=False),
    sa.Column('question_id', sa.Integer(), nullable=False),
    sa.Column('challenger_index', sa.Integer(), nullable=True),
    sa.Column('challenger_confidence', sa.String(), nullable=True),
    sa.Column('challenger_correct', sa.Boolean(), nullable=True),
    sa.Column('rival_index', sa.Integer(), nullable=True),
    sa.Column('rival_confidence', sa.String(), nullable=True),
    sa.Column('rival_correct', sa.Boolean(), nullable=True),
    sa.Column('status', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('resolved_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['board_id'], ['boards.id'], ),
    sa.ForeignKeyConstraint(['challenger_team_id'], ['teams.id'], ),
    sa.ForeignKeyConstraint(['question_id'], ['questions.id'], ),
    sa.ForeignKeyConstraint(['rival_team_id'], ['teams.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('board_duels', schema=None) as batch_op:
        for col in ('id', 'board_id', 'challenger_team_id', 'rival_team_id', 'question_id'):
            batch_op.create_index(batch_op.f(f'ix_board_duels_{col}'), [col], unique=False)

    op.create_table('board_rebounds',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('board_id', sa.Integer(), nullable=False),
    sa.Column('question_id', sa.Integer(), nullable=False),
    sa.Column('from_team_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('taken_by_team_id', sa.Integer(), nullable=True),
    sa.Column('taken_session', sa.Integer(), nullable=True),
    sa.Column('taken_at', sa.DateTime(), nullable=True),
    sa.Column('selected_index', sa.Integer(), nullable=True),
    sa.Column('confidence', sa.String(), nullable=True),
    sa.Column('correct', sa.Boolean(), nullable=True),
    sa.Column('answered_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['board_id'], ['boards.id'], ),
    sa.ForeignKeyConstraint(['from_team_id'], ['teams.id'], ),
    sa.ForeignKeyConstraint(['question_id'], ['questions.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('board_rebounds', schema=None) as batch_op:
        for col in ('id', 'board_id', 'question_id', 'from_team_id'):
            batch_op.create_index(batch_op.f(f'ix_board_rebounds_{col}'), [col], unique=False)

    op.create_table('board_explains',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('board_id', sa.Integer(), nullable=False),
    sa.Column('team_id', sa.Integer(), nullable=False),
    sa.Column('question_id', sa.Integer(), nullable=False),
    sa.Column('text', sa.Text(), nullable=True),
    sa.Column('status', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('written_at', sa.DateTime(), nullable=True),
    sa.Column('reviewed_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['board_id'], ['boards.id'], ),
    sa.ForeignKeyConstraint(['question_id'], ['questions.id'], ),
    sa.ForeignKeyConstraint(['team_id'], ['teams.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('board_explains', schema=None) as batch_op:
        for col in ('id', 'board_id', 'team_id', 'question_id'):
            batch_op.create_index(batch_op.f(f'ix_board_explains_{col}'), [col], unique=False)


def downgrade() -> None:
    op.drop_table('board_explains')
    op.drop_table('board_rebounds')
    op.drop_table('board_duels')
    with op.batch_alter_table('board_turns', schema=None) as batch_op:
        batch_op.drop_column('duel_pending')
