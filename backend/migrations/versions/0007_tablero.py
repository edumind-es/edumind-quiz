"""tablero: tablero asíncrono de los Cinco Mundos (fichas y turnos)

Revisión: 0007
Anterior: 0006
Creada: 2026-12-14
"""
from alembic import op
import sqlalchemy as sa


revision = '0007'
down_revision = '0006'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('boards',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('proposal_id', sa.Integer(), nullable=False),
    sa.Column('mode', sa.String(), nullable=False),
    sa.Column('length', sa.Integer(), nullable=False),
    sa.Column('advance', sa.Integer(), nullable=False),
    sa.Column('turns_per_session', sa.Integer(), nullable=False),
    sa.Column('turn_limit', sa.Integer(), nullable=False),
    sa.Column('session', sa.Integer(), nullable=False),
    sa.Column('cells_json', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('finished_at', sa.DateTime(), nullable=True),
    sa.Column('result', sa.String(), nullable=True),
    sa.Column('winner_team_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['proposal_id'], ['proposals.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('boards', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_boards_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_boards_proposal_id'), ['proposal_id'], unique=False)

    op.create_table('board_pieces',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('board_id', sa.Integer(), nullable=False),
    sa.Column('team_id', sa.Integer(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('session_turns', sa.Integer(), nullable=False),
    sa.Column('turns_session', sa.Integer(), nullable=False),
    sa.Column('total_turns', sa.Integer(), nullable=False),
    sa.Column('help_tokens', sa.Integer(), nullable=False),
    sa.Column('streak', sa.Integer(), nullable=False),
    sa.Column('arrived_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['board_id'], ['boards.id'], ),
    sa.ForeignKeyConstraint(['team_id'], ['teams.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('board_pieces', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_board_pieces_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_board_pieces_board_id'), ['board_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_board_pieces_team_id'), ['team_id'], unique=False)

    op.create_table('board_turns',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('board_id', sa.Integer(), nullable=False),
    sa.Column('team_id', sa.Integer(), nullable=False),
    sa.Column('question_id', sa.Integer(), nullable=False),
    sa.Column('session', sa.Integer(), nullable=False),
    sa.Column('start_position', sa.Integer(), nullable=False),
    sa.Column('selected_index', sa.Integer(), nullable=True),
    sa.Column('correct', sa.Boolean(), nullable=True),
    sa.Column('confidence', sa.String(), nullable=True),
    sa.Column('advanced', sa.Integer(), nullable=False),
    sa.Column('started_at', sa.DateTime(), nullable=False),
    sa.Column('answered_at', sa.DateTime(), nullable=True),
    sa.Column('help_pending', sa.Boolean(), nullable=False),
    sa.Column('help_to_team_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['board_id'], ['boards.id'], ),
    sa.ForeignKeyConstraint(['question_id'], ['questions.id'], ),
    sa.ForeignKeyConstraint(['team_id'], ['teams.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('board_turns', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_board_turns_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_board_turns_board_id'), ['board_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_board_turns_question_id'), ['question_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_board_turns_team_id'), ['team_id'], unique=False)


def downgrade() -> None:
    op.drop_table('board_turns')
    op.drop_table('board_pieces')
    op.drop_table('boards')
