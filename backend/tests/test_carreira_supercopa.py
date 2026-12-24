"""Modo carreira, etapa 6: a Supercopa entre os aprovados e o fechamento do semestre na homologação."""

import pytest

from app.carreira import supercopa
from app.simulacao.sementes import derivar
from tests import test_atividades
from tests.test_atividades import Aluno
from tests.test_carreira_missoes import entregar_pelo_colab, liberar

liga = test_atividades.liga
ana = test_atividades.ana


def participantes(*notas):
    return [{"aluno_id": i + 1, "xp": n} for i, n in enumerate(notas)]


def test_chance_pela_potencia_do_xp():
    assert supercopa.chance(90, 60, 2) == pytest.approx(8100 / 11700)
    assert supercopa.chance(90, 60, 1) == pytest.approx(0.6)
    assert supercopa.chance(90, 60, 3) > supercopa.chance(90, 60, 2) > supercopa.chance(90, 60, 1)
    assert supercopa.chance(70, 70) == 0.5 and supercopa.chance(0, 0) == 0.5


def test_chave_com_folgas_para_quem_tem_mais_xp():
    assert supercopa.ordem_das_sementes(8) == [1, 8, 4, 5, 2, 7, 3, 6]
    r = supercopa.sortear(participantes(61, 95, 70, 88, 64), 2, derivar("teste", "chave"))
    primeira = r["fases"][0]
    assert primeira["nome"] == "quartas" and [f["nome"] for f in r["fases"]] == ["quartas", "semifinal", "final"]
    folgas = {c["a"] for c in primeira["confrontos"] if c["folga"]}
    assert folgas == {2, 4, 3}  # as três maiores notas: 95, 88 e 70
    [jogo] = [c for c in primeira["confrontos"] if not c["folga"]]
    assert {jogo["a"], jogo["b"]} == {5, 1}  # 64 contra 61
    assert r["campeao"] == r["fases"][-1]["confrontos"][0]["vencedor"]
    for c in (c for f in r["fases"] for c in f["confrontos"] if not c["folga"]):
        a_venceu = c["vencedor"] == c["a"]
        if c["penaltis_a"] is None:
            assert (c["gols_a"] > c["gols_b"]) == a_venceu
        else:
            assert c["gols_a"] == c["gols_b"] and (c["penaltis_a"] > c["penaltis_b"]) == a_venceu


def test_um_aprovado_e_campeao_sem_jogar_e_sem_aprovados_nao_ha_supercopa():
    assert supercopa.sortear(participantes(75), 2, "0" * 16) == {"fases": [], "campeao": 1}
    assert supercopa.sortear([], 2, "0" * 16) == {"fases": [], "campeao": None}


def test_quem_tem_mais_xp_passa_mais_vezes():
    vitorias = sum(
        supercopa.sortear(participantes(90, 60), 2, derivar("final", i))["campeao"] == 1 for i in range(2000)
    )
    assert vitorias / 2000 == pytest.approx(8100 / 11700, abs=0.03)


def test_sorteio_e_sempre_o_mesmo():
    a = supercopa.sortear(participantes(61, 95, 70, 88), 2, derivar("x", 1))
    assert a == supercopa.sortear(participantes(61, 95, 70, 88), 2, derivar("x", 1))


@pytest.fixture
def turma(prof, liga, ana, monkeypatch):
    bia = Aluno(liga["codigo"], clube="Raio Verde", nome="Bia Lima")
    caio = Aluno(liga["codigo"], clube="Onda Rubra", nome="Caio Reis")
    for aluno, uf in ((ana, "MG"), (bia, "SP"), (caio, "BA")):
        assert aluno.web.post("aluno/carreira", json={"estado": uf}).status_code == 201
    notas = {"Ana Souza": 82.0, "Bia Lima": 64.5, "Caio Reis": 41.0}
    monkeypatch.setattr(supercopa, "nota_final", lambda db, u: notas[u.aluno.nome])
    return ana, bia, caio


def test_homologar_sorteia_a_supercopa_e_fecha_o_semestre(prof, liga, turma, db):
    ana, bia, caio = turma
    liberar(prof, liga)
    previa = prof.get(f"{liga['url']}/supercopa").json()
    assert previa["sorteada"] is False and previa["k"] == 2
    assert [(p["aluno"], p["aprovado"]) for p in previa["previa"]] == [
        ("Ana Souza", True), ("Bia Lima", True), ("Caio Reis", False)
    ]  # fmt: skip
    assert prof.patch(liga["url"], json={"configuracoes": {"supercopa_k": 3}}).status_code == 200
    assert prof.patch(liga["url"], json={"configuracoes": {"supercopa_k": 4}}).status_code == 422
    assert ana.web.get("aluno/carreira/supercopa").json() == {"sorteada": False}

    r = prof.post(f"{liga['url']}/homologar").json()
    sorteio = r["supercopa"]
    assert sorteio["sorteada"] and sorteio["k"] == 3
    assert [p["aluno"] for p in sorteio["participantes"]] == ["Ana Souza", "Bia Lima"]
    [final] = sorteio["fases"]
    assert final["nome"] == "final" and final["confrontos"][0]["chance_a"] == pytest.approx(
        82**3 / (82**3 + 64.5**3), abs=1e-4
    )
    # Homologar de novo não sorteia outra vez
    assert prof.post(f"{liga['url']}/homologar").json()["supercopa"] == sorteio

    visto = bia.web.get("aluno/carreira/supercopa").json()
    assert visto["classificado"] is True and visto["campeao"] in (0, 1)
    assert "xp" not in str(visto) and "chance" not in str(visto) and "aluno_id" not in str(visto)
    assert [p["voce"] for p in visto["participantes"]] == [False, True]
    assert caio.web.get("aluno/carreira/supercopa").json()["classificado"] is False

    # Depois da homologação, nada mais muda a nota
    assert prof.get(liga["url"]).status_code == 200
    assert prof.post(f"{liga['url']}/missoes").json()["erro"] == "semestre_homologado"
    assert prof.patch(liga["url"], json={"configuracoes": {"supercopa_k": 1}}).json()["erro"] == "semestre_homologado"
    assert ana.colab.get("colab/rodada", headers={"X-Missao": "1"}).json()["erro"] == "semestre_homologado"
    assert ana.web.put("aluno/relatorio?missao=1", json={"texto": test_atividades.TEXTO}).json()["erro"] == (
        "semestre_homologado"
    )


def test_homologar_joga_rodada_que_esperava_correcao(prof, liga, ana, db):
    """Um relatório que nunca foi corrigido passa a contar zero, e a rodada que esperava por ele acontece."""
    from app.carreira import universo as universos
    from app.modelos import Universo

    assert ana.web.post("aluno/carreira", json={"estado": "MG"}).status_code == 201
    liberar(prof, liga, 5)
    for numero in range(1, 6):
        entregar_pelo_colab(ana, db, numero)
        if numero == 1:
            ana.colab.post(
                "colab/carreira/scouting",
                json={
                    "alvos": [1, 2],
                    "texto": "Jogadores jovens com mais gols por 90 minutos que a reputação indica.",
                },
            )
    assert ana.web.put("aluno/relatorio?missao=5", json={"texto": test_atividades.TEXTO}).status_code == 200
    u = db.query(Universo).one()
    assert universos.situacao(db, u) == "aguardando_relatorio"  # o da missão 1 nem veio
    prof.post(f"{liga['url']}/homologar")
    db.expire_all()
    assert universos.situacao(db, db.query(Universo).one()) == "pronta"
    assert ana.web.get("aluno/carreira").json()["universo"]["fases"][0]["posicao_final"] is not None
