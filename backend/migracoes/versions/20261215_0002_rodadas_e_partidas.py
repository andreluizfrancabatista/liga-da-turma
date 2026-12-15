"""rodadas e partidas

Revisão: 0002
Anterior: 0001
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "rodada",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("liga_id", sa.Integer(), nullable=False),
        sa.Column("numero", sa.Integer(), nullable=False),
        sa.Column("modulo", sa.String(length=40), nullable=False),
        sa.Column("com_sujeira", sa.Boolean(), nullable=False),
        sa.Column("jornadas", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "aberta", "fechada", "publicada", name="status", native_enum=False, create_constraint=True, length=20
            ),
            nullable=False,
        ),
        sa.Column("aberta_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("fechada_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("publicada_em", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("jornadas BETWEEN 1 AND 5", name=op.f("ck_rodada_jornadas")),
        sa.ForeignKeyConstraint(["liga_id"], ["liga.id"], name=op.f("fk_rodada_liga_id_liga"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_rodada")),
        sa.UniqueConstraint("liga_id", "numero", name=op.f("uq_rodada_liga_id")),
    )
    op.create_index(
        "uq_rodada_em_andamento", "rodada", ["liga_id"], unique=True, postgresql_where=sa.text("status <> 'publicada'")
    )
    op.create_table(
        "jogador",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("clube_id", sa.Integer(), nullable=False),
        sa.Column("numero", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(length=80), nullable=False),
        sa.Column("posicao", sa.String(length=3), nullable=False),
        sa.Column("idade", sa.Integer(), nullable=False),
        sa.Column("altura_cm", sa.Integer(), nullable=False),
        sa.Column("peso_kg", sa.Integer(), nullable=False),
        sa.Column("pe", sa.String(length=10), nullable=False),
        sa.Column("atributos", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("propensao_oculta", sa.Double(), nullable=False),
        sa.Column("carga", sa.Double(), nullable=False),
        sa.Column("fora_por", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["clube_id"], ["clube.id"], name=op.f("fk_jogador_clube_id_clube"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_jogador")),
        sa.UniqueConstraint("clube_id", "numero", name=op.f("uq_jogador_clube_id")),
    )
    op.create_table(
        "partida",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("liga_id", sa.Integer(), nullable=False),
        sa.Column("rodada_id", sa.Integer(), nullable=True),
        sa.Column("temporada", sa.Integer(), nullable=False),
        sa.Column("jornada", sa.Integer(), nullable=False),
        sa.Column("mandante_id", sa.Integer(), nullable=False),
        sa.Column("visitante_id", sa.Integer(), nullable=False),
        sa.Column("gols_mandante", sa.Integer(), nullable=False),
        sa.Column("gols_visitante", sa.Integer(), nullable=False),
        sa.Column("semente", sa.String(length=64), nullable=False),
        sa.Column("versao_motor", sa.Integer(), nullable=False),
        sa.Column("forcas", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("estatisticas", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("eventos", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(["liga_id"], ["liga.id"], name=op.f("fk_partida_liga_id_liga"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["mandante_id"], ["clube.id"], name=op.f("fk_partida_mandante_id_clube"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["rodada_id"], ["rodada.id"], name=op.f("fk_partida_rodada_id_rodada"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["visitante_id"], ["clube.id"], name=op.f("fk_partida_visitante_id_clube"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_partida")),
        sa.UniqueConstraint("liga_id", "temporada", "jornada", "mandante_id", name=op.f("uq_partida_liga_id")),
    )
    op.create_index(op.f("ix_partida_mandante_id"), "partida", ["mandante_id"], unique=False)
    op.create_index(op.f("ix_partida_rodada_id"), "partida", ["rodada_id"], unique=False)
    op.create_index(op.f("ix_partida_visitante_id"), "partida", ["visitante_id"], unique=False)
    op.add_column("clube", sa.Column("ordem", sa.Integer(), nullable=True))
    op.add_column(
        "clube",
        sa.Column(
            "perfil_oculto",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
    )

    # Ligas iniciadas na etapa 1 não têm elenco nem calendário, que são criados ao iniciar.
    # Voltam para "em preparação", com os alunos: o professor clica em "Iniciar liga" de novo.
    op.execute("UPDATE liga SET status = 'preparacao', ativada_em = NULL WHERE status = 'ativa'")
    op.execute(
        "UPDATE liga SET status_antes_de_arquivar = 'preparacao', ativada_em = NULL WHERE status_antes_de_arquivar = 'ativa'"
    )


def downgrade() -> None:
    op.drop_column("clube", "perfil_oculto")
    op.drop_column("clube", "ordem")
    op.drop_index(op.f("ix_partida_visitante_id"), table_name="partida")
    op.drop_index(op.f("ix_partida_rodada_id"), table_name="partida")
    op.drop_index(op.f("ix_partida_mandante_id"), table_name="partida")
    op.drop_table("partida")
    op.drop_table("jogador")
    op.drop_index("uq_rodada_em_andamento", table_name="rodada", postgresql_where=sa.text("status <> 'publicada'"))
    op.drop_table("rodada")
