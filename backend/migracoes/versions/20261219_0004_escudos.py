"""escudos dos clubes

Revisão: 0004
Anterior: 0003
"""

import json
import random

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

# Cópia das listas de app/dados/escudos.py nesta data: a migração não deve mudar se as listas mudarem depois
FORMAS = ("classico", "frances", "redondo", "hexagono", "losango", "flamula")
PADROES = ("liso", "listras", "faixa_diagonal", "metade", "cruz", "xadrez", "faixa_horizontal", "chevron")
SIMBOLOS = (
    "bola", "estrela", "raio", "coroa", "leao", "aguia", "lobo", "touro", "tubarao", "coruja",
    "castelo", "ancora", "arvore", "montanha", "chama", "onda", "engrenagem", "grafico",
)  # fmt: skip


def upgrade() -> None:
    op.add_column(
        "clube",
        sa.Column(
            "escudo", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False
        ),
    )
    conexao = op.get_bind()
    for (clube_id,) in conexao.execute(sa.text("SELECT id FROM clube")):
        escudo = {
            "forma": random.choice(FORMAS),
            "padrao": random.choice(PADROES),
            "simbolo": random.choice(SIMBOLOS),
            "cor_simbolo": random.choice(("secundaria", "branco")),
        }
        conexao.execute(
            sa.text("UPDATE clube SET escudo = CAST(:e AS jsonb) WHERE id = :i"),
            {"e": json.dumps(escudo), "i": clube_id},
        )
    op.alter_column("clube", "escudo", server_default=None)


def downgrade() -> None:
    op.drop_column("clube", "escudo")
