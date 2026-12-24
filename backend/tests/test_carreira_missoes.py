"""Modo carreira, etapa 5: missões liberadas pelo professor, escolha da missão, prazo, abertura e festa."""

import pytest
from sqlalchemy import select

from app.carreira import economia, missoes
from app.modelos import LancamentoCarreira, Tarefa
from tests import test_atividades
from tests.test_atividades import TEXTO, gabarito

liga = test_atividades.liga
ana = test_atividades.ana
JUSTIFICATIVA = "Jogadores jovens com mais gols por 90 minutos do que a reputação indica."


@pytest.fixture
def ana_mg(prof, liga, ana):
    assert ana.web.post("aluno/carreira", json={"estado": "MG"}).status_code == 201
    return ana


def liberar(prof, liga, vezes=1):
    for _ in range(vezes):
        r = prof.post(f"{liga['url']}/missoes")
        assert r.status_code == 201, r.text
    return r.json()


def entregar_pelo_colab(aluno, db, numero, certas=True):
    cabecalho = {"X-Missao": str(numero)}
    rodada = aluno.colab.get("colab/rodada", headers=cabecalho).json()
    assert rodada["numero"] == numero
    for t in rodada["tarefas"]:
        if t["codigo"] == "sc":
            continue
        resposta = gabarito(db, t["codigo"]) if certas else "errado"
        r = aluno.colab.post(f"colab/entregas/{t['codigo']}", headers=cabecalho, json={"resposta": resposta})
        assert r.status_code == 200, r.text
    return rodada


def relatorio_corrigido(prof, liga, aluno, numero, nota=3):
    """Envia o relatório da missão e o professor corrige: é isso que faz a rodada acontecer."""
    assert aluno.web.put(f"aluno/relatorio?missao={numero}", json={"texto": TEXTO}).status_code == 200
    for r in prof.get(f"{liga['url']}/relatorios").json():
        if r["nota"] is None:
            prof.put(f"{liga['url']}/relatorios/{r['id']}", json={"nota": nota, "comentario": "ok"})


def situacao(aluno, numero):
    return next(m for m in aluno.web.get("aluno/missoes").json() if m["numero"] == numero)


def test_professor_libera_na_ordem(prof, liga, ana_mg):
    painel = liberar(prof, liga, 2)
    assert [(m["numero"], m["modulo"], m["xp"]) for m in painel["missoes"]] == [(1, "abertura", 5), (2, "limpeza-1", 7)]
    assert painel["proxima"] == "limpeza-2" and painel["alunos_com_estado"] == 1
    plano = painel["plano"]
    assert len(plano) == 15 and [m["fase"] for m in plano] == [1] * 5 + [2] * 5 + [3] * 5
    assert [m["situacao"] for m in plano[:4]] == ["prazo_aberto", "prazo_aberto", "proxima", "nao_liberada"]
    prof.post(f"{liga['url']}/missoes/1/encerrar")
    plano = prof.get(f"{liga['url']}/missoes").json()["plano"]
    assert plano[0]["situacao"] == "prazo_encerrado" and plano[2]["liberada_em"] is None
    liberar(prof, liga, len(missoes.MISSOES) - 2)
    assert prof.post(f"{liga['url']}/missoes").json()["erro"] == "sem_missoes"


def test_abertura_se_completa_com_o_primeiro_scouting(prof, liga, ana_mg, db):
    liberar(prof, liga)
    rodada = entregar_pelo_colab(ana_mg, db, 1)
    assert [t["codigo"] for t in rodada["tarefas"]] == ["sc", "t1", "t2", "t3"]
    assert ana_mg.colab.post("colab/entregas/sc", json={"resposta": 1}).json()["erro"] == "tarefa_de_scouting"
    assert situacao(ana_mg, 1)["entregue"] is False  # falta o relatório de scouting

    ana_mg.colab.post("colab/carreira/scouting", json={"alvos": [1, 2], "texto": JUSTIFICATIVA})
    m = situacao(ana_mg, 1)
    assert m["entregue"] is True and m["tarefas_enviadas"] == 4
    sc = db.scalar(select(Tarefa).where(Tarefa.codigo == "sc"))
    assert sc.melhor_fracao == 1
    u = ana_mg.web.get("aluno/carreira").json()["universo"]
    assert (u["rodadas_jogadas"], u["situacao"]) == (0, "aguardando_relatorio")  # a rodada espera o relatório
    relatorio_corrigido(prof, liga, ana_mg, 1, nota=0)
    u = ana_mg.web.get("aluno/carreira").json()["universo"]
    assert u["rodadas_jogadas"] == 1 and u["aproveitamento"] == 80  # 4 tarefas certas (4 XP), relatório com zero


def test_varias_missoes_abertas_e_a_escolha_pelo_site_e_pelo_colab(prof, liga, ana_mg, db):
    liberar(prof, liga, 3)
    # Sem número, o site e o Colab mostram a primeira ainda não entregue
    assert ana_mg.web.get("aluno/atividade").json()["missao"] == 1
    assert ana_mg.colab.get("colab/rodada").json()["numero"] == 1
    entregar_pelo_colab(ana_mg, db, 3, certas=False)  # fora de ordem: vale, e a rodada acontece com a correção
    relatorio_corrigido(prof, liga, ana_mg, 3)
    assert ana_mg.web.get("aluno/carreira").json()["universo"]["rodadas_jogadas"] == 1
    assert ana_mg.web.get("aluno/atividade?missao=2").json()["missao"] == 2
    assert ana_mg.web.get("aluno/atividade?missao=9").json()["erro"] == "missao_nao_liberada"
    assert [m["numero"] for m in ana_mg.web.get("aluno/missoes").json()] == [1, 2, 3]


def test_prazo_encerrado_paga_metade_e_fecha_o_relatorio(prof, liga, ana_mg, db):
    liberar(prof, liga, 2)
    ana_mg.web.get("aluno/atividade?missao=2")
    assert ana_mg.web.put("aluno/relatorio?missao=2", json={"texto": TEXTO}).status_code == 200
    prof.post(f"{liga['url']}/missoes/2/encerrar")
    assert ana_mg.web.put("aluno/relatorio?missao=2", json={"texto": TEXTO}).json()["erro"] == "prazo_encerrado"
    entregar_pelo_colab(ana_mg, db, 2)  # depois do prazo: ainda vale XP e joga a rodada
    m = situacao(ana_mg, 2)
    assert m["entregue"] and m["atrasada"] and not m["prazo_aberto"]
    entrega = db.scalar(select(LancamentoCarreira).where(LancamentoCarreira.tipo == "entrega"))
    assert entrega.valor == economia.PAGAMENTO_ENTREGA * economia.FATOR_ATRASO


def test_festa_da_torcida(prof, liga, ana_mg, db):
    festa = {"cor": "#ff6600", "lema": "Dados na veia, bola na rede"}
    assert ana_mg.web.post("aluno/carreira/festa", json=festa).json()["erro"] == "missao_nao_liberada"
    liberar(prof, liga, missoes.FESTA)
    assert ana_mg.web.get(f"aluno/atividade?missao={missoes.FESTA}").json()["erro"] == "missao_no_jogo"
    u = ana_mg.web.post("aluno/carreira/festa", json=festa).json()["universo"]
    assert u["festa"] == {"cor": "#FF6600", "lema": "Dados na veia, bola na rede"}
    assert u["missoes_entregues"] == 1 and u["rodadas_jogadas"] == 1
    assert situacao(ana_mg, missoes.FESTA)["entregue"] is True


def test_dinheiro_de_cada_tarefa(prof, liga, ana_mg, db):
    liberar(prof, liga, 2)
    a = ana_mg.web.get("aluno/atividade?missao=2").json()
    # 7 XP: tarefas de 1, 1 e 2 XP e relatório de até 3 XP; a qualidade (R$ 400 mil) se divide igual
    assert a["dinheiro"] == {"entrega": 600_000, "entregue": False, "relatorio": 0, "relatorio_maximo": 171_000}
    assert [(t["xp_maximo"], t["reais_maximo"]) for t in a["tarefas"]] == [(1, 57_000), (1, 57_000), (2, 114_000)]
    assert all(t["reais"] == 0 for t in a["tarefas"])
    entregar_pelo_colab(ana_mg, db, 2)
    a = ana_mg.web.get("aluno/atividade?missao=2").json()
    assert a["dinheiro"]["entregue"] and all(t["reais"] == t["reais_maximo"] for t in a["tarefas"])
    relatorio_corrigido(prof, liga, ana_mg, 2, nota=3)
    a = ana_mg.web.get("aluno/atividade?missao=2").json()
    assert a["dinheiro"]["relatorio"] == a["dinheiro"]["relatorio_maximo"]
    pagos = sum(
        x["valor"] for x in ana_mg.web.get("aluno/carreira/clube").json()["extrato"] if x["tipo"] == "qualidade"
    )
    assert abs(pagos - 400_000) <= 3_000  # o que a tela mostra é o que foi pago


def test_xp_inteiro_e_cada_missao_soma_o_seu_valor():
    from app.servicos import xp

    for m in missoes.MISSOES[:-1]:
        tarefas = missoes.XP_DAS_TAREFAS.get(m.numero, missoes.XP_DAS_TAREFAS_PADRAO)
        assert all(isinstance(v, int) for v in tarefas.values())
        assert sum(tarefas.values()) + xp.do_relatorio(0, 3, m.numero) == m.xp
    assert [xp.do_relatorio(0, n, 7) for n in (None, 0, 1, 2, 3)] == [0, 0, 1, 2, 3]  # a nota é o XP
    assert [xp.do_relatorio(0, n, 1) for n in (0, 1, 2, 3)] == [0, 0, 1, 1]  # na missão 1, até 1 XP
    assert [xp.obtido(2, f) for f in (0, 0.2, 0.25, 0.4, 0.75, 1)] == [0, 0, 1, 1, 2, 2]
