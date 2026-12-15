"""base

Revisão: 0001
Anterior:
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "limite_taxa",
        sa.Column("chave", sa.String(length=64), nullable=False),
        sa.Column("expira_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("contagem", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("chave", name=op.f("pk_limite_taxa")),
    )
    op.create_index(op.f("ix_limite_taxa_expira_em"), "limite_taxa", ["expira_em"], unique=False)
    op.create_table(
        "professor",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column("senha_hash", sa.String(length=255), nullable=False),
        sa.Column("ativo", sa.Boolean(), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_professor")),
        sa.UniqueConstraint("email", name=op.f("uq_professor_email")),
    )
    op.create_table(
        "liga",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("professor_id", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column("codigo", sa.String(length=12), nullable=False),
        sa.Column("segredo", sa.String(length=64), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "preparacao",
                "ativa",
                "encerrada",
                "arquivada",
                name="status",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("status_antes_de_arquivar", sa.String(length=20), nullable=True),
        sa.Column("configuracoes", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("criada_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("ativada_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("encerrada_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("arquivada_em", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["professor_id"], ["professor.id"], name=op.f("fk_liga_professor_id_professor"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_liga")),
        sa.UniqueConstraint("codigo", name=op.f("uq_liga_codigo")),
    )
    op.create_index(op.f("ix_liga_professor_id"), "liga", ["professor_id"], unique=False)
    op.create_table(
        "clube",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("liga_id", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(length=40), nullable=False),
        sa.Column("nome_chave", sa.String(length=60), nullable=False),
        sa.Column("cor_primaria", sa.String(length=7), nullable=False),
        sa.Column("cor_secundaria", sa.String(length=7), nullable=False),
        sa.ForeignKeyConstraint(["liga_id"], ["liga.id"], name=op.f("fk_clube_liga_id_liga"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_clube")),
        sa.UniqueConstraint("liga_id", "nome_chave", name=op.f("uq_clube_liga_id")),
    )
    op.create_table(
        "aluno",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("clube_id", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column("pin_hash", sa.String(length=255), nullable=False),
        sa.Column("versao_token", sa.Integer(), nullable=False),
        sa.Column("entrou_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("ultimo_acesso_em", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["clube_id"], ["clube.id"], name=op.f("fk_aluno_clube_id_clube"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_aluno")),
        sa.UniqueConstraint("clube_id", name=op.f("uq_aluno_clube_id")),
    )
    op.create_table(
        "sessao",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("hash", sa.String(length=64), nullable=False),
        sa.Column("professor_id", sa.Integer(), nullable=True),
        sa.Column("aluno_id", sa.Integer(), nullable=True),
        sa.Column("expira_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("(professor_id IS NULL) <> (aluno_id IS NULL)", name=op.f("ck_sessao_um_dono")),
        sa.ForeignKeyConstraint(["aluno_id"], ["aluno.id"], name=op.f("fk_sessao_aluno_id_aluno"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["professor_id"], ["professor.id"], name=op.f("fk_sessao_professor_id_professor"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sessao")),
        sa.UniqueConstraint("hash", name=op.f("uq_sessao_hash")),
    )
    op.create_index(op.f("ix_sessao_aluno_id"), "sessao", ["aluno_id"], unique=False)
    op.create_index(op.f("ix_sessao_expira_em"), "sessao", ["expira_em"], unique=False)
    op.create_index(op.f("ix_sessao_professor_id"), "sessao", ["professor_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_sessao_professor_id"), table_name="sessao")
    op.drop_index(op.f("ix_sessao_expira_em"), table_name="sessao")
    op.drop_index(op.f("ix_sessao_aluno_id"), table_name="sessao")
    op.drop_table("sessao")
    op.drop_table("aluno")
    op.drop_table("clube")
    op.drop_index(op.f("ix_liga_professor_id"), table_name="liga")
    op.drop_table("liga")
    op.drop_table("professor")
    op.drop_index(op.f("ix_limite_taxa_expira_em"), table_name="limite_taxa")
    op.drop_table("limite_taxa")
