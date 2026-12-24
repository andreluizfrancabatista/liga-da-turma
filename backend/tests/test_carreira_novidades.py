"""Marcas de novidade nas abas do aluno: missão liberada, rodada jogada e resposta do banco."""

from tests import test_atividades, test_carreira_economia
from tests.test_carreira_missoes import entregar_pelo_colab, liberar, relatorio_corrigido

liga = test_atividades.liga
ana = test_atividades.ana
ana_mg = test_carreira_economia.ana_mg
MOTIVO = "Preciso de dinheiro para contratar um atacante analisado no scouting."


def novas(aluno):
    return aluno.web.get("aluno/carreira/novidades").json()["novas"]


def test_marcas_aparecem_e_somem_ao_abrir_a_aba(prof, liga, ana_mg, db):
    assert novas(ana_mg) == {"carreira": False, "missoes": False, "gestao": False}
    liberar(prof, liga, 2)
    assert novas(ana_mg)["missoes"] is True
    assert ana_mg.web.post("aluno/carreira/novidades/missoes").json()["novas"]["missoes"] is False
    liberar(prof, liga)
    assert novas(ana_mg)["missoes"] is True  # outra missão: a marca volta

    entregar_pelo_colab(ana_mg, db, 2)
    assert novas(ana_mg)["carreira"] is False  # entregar não basta: a rodada espera a correção
    relatorio_corrigido(prof, liga, ana_mg, 2)
    assert novas(ana_mg)["carreira"] is True
    ana_mg.web.post("aluno/carreira/novidades/carreira")
    assert novas(ana_mg)["carreira"] is False

    ana_mg.web.post("aluno/carreira/emprestimos", json={"valor": 200_000, "justificativa": MOTIVO})
    assert novas(ana_mg)["gestao"] is False
    [pedido] = prof.get(f"{liga['url']}/emprestimos").json()
    prof.post(f"{liga['url']}/emprestimos/{pedido['id']}", json={"aprovar": True})
    assert novas(ana_mg)["gestao"] is True
    ana_mg.web.post("aluno/carreira/novidades/gestao")
    assert novas(ana_mg) == {"carreira": False, "missoes": True, "gestao": False}
    assert ana_mg.web.post("aluno/carreira/novidades/mercado").json()["erro"] == "nao_encontrado"
