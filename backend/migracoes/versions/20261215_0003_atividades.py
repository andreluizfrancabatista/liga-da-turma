"""atividades

Revisão: 0003
Anterior: 0002
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "decisao",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("rodada_id", sa.Integer(), nullable=False),
        sa.Column("aluno_id", sa.Integer(), nullable=False),
        sa.Column("escolha", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("qualidade", sa.Double(), nullable=False),
        sa.Column("atualizada_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["aluno_id"], ["aluno.id"], name=op.f("fk_decisao_aluno_id_aluno"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["rodada_id"], ["rodada.id"], name=op.f("fk_decisao_rodada_id_rodada"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_decisao")),
        sa.UniqueConstraint("rodada_id", "aluno_id", name=op.f("uq_decisao_rodada_id")),
    )
    op.create_index(op.f("ix_decisao_aluno_id"), "decisao", ["aluno_id"], unique=False)
    op.create_table(
        "pacote",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("rodada_id", sa.Integer(), nullable=False),
        sa.Column("aluno_id", sa.Integer(), nullable=False),
        sa.Column("decisao", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["aluno_id"], ["aluno.id"], name=op.f("fk_pacote_aluno_id_aluno"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["rodada_id"], ["rodada.id"], name=op.f("fk_pacote_rodada_id_rodada"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pacote")),
        sa.UniqueConstraint("rodada_id", "aluno_id", name=op.f("uq_pacote_rodada_id")),
    )
    op.create_index(op.f("ix_pacote_aluno_id"), "pacote", ["aluno_id"], unique=False)
    op.create_table(
        "relatorio",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("rodada_id", sa.Integer(), nullable=False),
        sa.Column("aluno_id", sa.Integer(), nullable=False),
        sa.Column("texto", sa.Text(), nullable=False),
        sa.Column("imagem", sa.LargeBinary(), nullable=True),
        sa.Column("tem_imagem", sa.Boolean(), nullable=False),
        sa.Column("nota", sa.Integer(), nullable=True),
        sa.Column("comentario", sa.Text(), nullable=False),
        sa.Column("enviado_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("corrigido_em", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("nota BETWEEN 0 AND 3", name=op.f("ck_relatorio_nota")),
        sa.ForeignKeyConstraint(
            ["aluno_id"], ["aluno.id"], name=op.f("fk_relatorio_aluno_id_aluno"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["rodada_id"], ["rodada.id"], name=op.f("fk_relatorio_rodada_id_rodada"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_relatorio")),
        sa.UniqueConstraint("rodada_id", "aluno_id", name=op.f("uq_relatorio_rodada_id")),
    )
    op.create_index(op.f("ix_relatorio_aluno_id"), "relatorio", ["aluno_id"], unique=False)
    op.create_table(
        "tabela_pacote",
        sa.Column("pacote_id", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(length=60), nullable=False),
        sa.Column("descricao", sa.JSON(), nullable=False),
        sa.Column("csv_gz", sa.LargeBinary(), nullable=False),
        sa.ForeignKeyConstraint(
            ["pacote_id"], ["pacote.id"], name=op.f("fk_tabela_pacote_pacote_id_pacote"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("pacote_id", "nome", name=op.f("pk_tabela_pacote")),
    )
    op.create_table(
        "tarefa",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("pacote_id", sa.Integer(), nullable=False),
        sa.Column("ordem", sa.Integer(), nullable=False),
        sa.Column("codigo", sa.String(length=10), nullable=False),
        sa.Column("modulo", sa.String(length=40), nullable=False),
        sa.Column("variacao", sa.String(length=60), nullable=False),
        sa.Column("tipo", sa.String(length=20), nullable=False),
        sa.Column("titulo", sa.String(length=120), nullable=False),
        sa.Column("enunciado", sa.Text(), nullable=False),
        sa.Column("dicas", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("correcao", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("gabarito", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("para_decidir", sa.Boolean(), nullable=False),
        sa.Column("xp_maximo", sa.Double(), nullable=False),
        sa.Column("melhor_fracao", sa.Double(), nullable=False),
        sa.Column("tentativas", sa.Integer(), nullable=False),
        sa.Column("dicas_vistas", sa.Integer(), nullable=False),
        sa.Column("concluida_em", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["pacote_id"], ["pacote.id"], name=op.f("fk_tarefa_pacote_id_pacote"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tarefa")),
        sa.UniqueConstraint("pacote_id", "codigo", name=op.f("uq_tarefa_pacote_id")),
    )
    op.create_table(
        "entrega",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("tarefa_id", sa.Integer(), nullable=False),
        sa.Column("resposta", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("fracao", sa.Double(), nullable=False),
        sa.Column("mensagem", sa.Text(), nullable=False),
        sa.Column("enviada_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["tarefa_id"], ["tarefa.id"], name=op.f("fk_entrega_tarefa_id_tarefa"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_entrega")),
    )
    op.create_index(op.f("ix_entrega_tarefa_id"), "entrega", ["tarefa_id"], unique=False)
    op.add_column("rodada", sa.Column("valor_xp", sa.Integer(), nullable=False, server_default="0"))
    # Rodadas abertas antes desta versão recebem o XP padrão do módulo na data desta migração
    for modulo, valor in {"limpeza-1": 60, "limpeza-2": 70, "visualizacao": 70}.items():
        op.execute(sa.text("UPDATE rodada SET valor_xp = :v WHERE modulo = :m").bindparams(v=valor, m=modulo))
    op.alter_column("rodada", "valor_xp", server_default=None)


def downgrade() -> None:
    op.drop_column("rodada", "valor_xp")
    op.drop_index(op.f("ix_entrega_tarefa_id"), table_name="entrega")
    op.drop_table("entrega")
    op.drop_table("tarefa")
    op.drop_table("tabela_pacote")
    op.drop_index(op.f("ix_relatorio_aluno_id"), table_name="relatorio")
    op.drop_table("relatorio")
    op.drop_index(op.f("ix_pacote_aluno_id"), table_name="pacote")
    op.drop_table("pacote")
    op.drop_index(op.f("ix_decisao_aluno_id"), table_name="decisao")
    op.drop_table("decisao")
