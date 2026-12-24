"""Só o modo carreira: apaga as ligas existentes e o que era do campeonato antigo

Revisão: 0011
Anterior: 0010
"""

from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Nenhuma liga é mantida: clubes, alunos, missões, carreiras e sessões de aluno saem em cascata
    op.execute("DELETE FROM sessao WHERE aluno_id IS NOT NULL")
    op.execute("DELETE FROM liga")
    op.drop_table("partida")
    op.drop_table("decisao")
    op.drop_column("clube", "ordem")
    op.drop_column("clube", "perfil_oculto")
    op.drop_column("pacote", "decisao")
    op.drop_column("rodada", "jornadas")
    op.drop_column("rodada", "com_sujeira")
    op.drop_column("rodada", "publicada_em")
    op.drop_column("tarefa", "para_decidir")
    op.drop_constraint(op.f("ck_rodada_status"), "rodada", type_="check")
    op.create_check_constraint(op.f("ck_rodada_status"), "rodada", "status IN ('aberta', 'fechada')")


def downgrade() -> None:
    raise NotImplementedError("As ligas do campeonato antigo foram apagadas: não há como voltar.")
