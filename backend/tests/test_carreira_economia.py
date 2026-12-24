"""Modo carreira, etapa 3: caixa, pagamentos das missões, mercado, departamentos e elenco."""

import pytest
from sqlalchemy import func, select

from app.carreira import economia
from app.carreira import universo as carreira
from app.modelos import Aluno as ModeloAluno
from app.modelos import Jogador, LancamentoCarreira, Pacote, Rodada, StatusRodada, Universo
from tests import test_atividades
from tests.test_atividades import TEXTO, Aluno, abrir, gabarito
from tests.test_carreira_universo import corrigir_todos, entregar_missao

liga = test_atividades.liga
ana = test_atividades.ana


@pytest.fixture
def ana_mg(prof, liga, ana):
    assert ana.web.post("aluno/carreira", json={"estado": "MG"}).status_code == 201
    return ana


def gestao(aluno) -> dict:
    return aluno.web.get("aluno/carreira/clube").json()


def conferir_caixa(db, universo_id=1):
    """O caixa é sempre a soma do extrato."""
    db.expire_all()
    soma = db.scalar(select(func.sum(LancamentoCarreira.valor)).where(LancamentoCarreira.universo_id == universo_id))
    assert db.get(Universo, universo_id).caixa == soma


# ------------------------------------------------------------ começo
def test_clube_comeca_pequeno(ana_mg, db):
    g = gestao(ana_mg)
    assert g["caixa"] == economia.CAIXA_INICIAL
    assert g["extrato"][0]["descricao"] == "Caixa inicial do clube"
    assert {d["nome"]: d["nivel"] for d in g["departamentos"]} == dict.fromkeys(economia.DEPARTAMENTOS, 1)
    assert len(g["elenco"]) == 18 and all(j["valor"] > 0 and j["salario"] > 0 for j in g["elenco"])
    assert not {"atributos", "potencial", "nota"} & set(g["elenco"][0])
    assert ana_mg.web.get("aluno/carreira").json()["universo"]["caixa"] == economia.CAIXA_INICIAL
    conferir_caixa(db)


# ------------------------------------------------------------ dinheiro das missões
def test_entrega_e_qualidade_pagam_e_a_rodada_cobra(prof, liga, ana_mg, db):
    abrir(prof, liga)
    codigos = [t["codigo"] for t in ana_mg.web.get("aluno/atividade").json()["tarefas"]]
    for codigo in codigos:
        ana_mg.enviar(codigo, "errado")
    tipos = {x["tipo"]: x["valor"] for x in gestao(ana_mg)["extrato"]}
    assert tipos["entrega"] == economia.PAGAMENTO_ENTREGA
    assert "qualidade" not in tipos  # tudo errado: nada de qualidade
    assert "bilheteria" not in tipos  # a rodada espera o relatório corrigido
    assert ana_mg.web.put("aluno/relatorio", json={"texto": TEXTO}).status_code == 200
    corrigir_todos(prof, liga, nota=0)
    tipos = {x["tipo"]: x["valor"] for x in gestao(ana_mg)["extrato"]}
    assert tipos["bilheteria"] == economia.BILHETERIA[1] and tipos["salarios"] < 0

    ana_mg.enviar(codigos[0], gabarito(db, codigos[0]))  # melhorou o XP: paga a diferença
    primeira = [x for x in gestao(ana_mg)["extrato"] if x["tipo"] == "qualidade"]
    assert len(primeira) == 1 and primeira[0]["valor"] > 0
    ana_mg.enviar(codigos[0], gabarito(db, codigos[0]))  # o mesmo XP de novo: nada a pagar
    assert len([x for x in gestao(ana_mg)["extrato"] if x["tipo"] == "qualidade"]) == 1
    conferir_caixa(db)


def test_tudo_certo_paga_a_qualidade_proporcional(prof, liga, ana_mg, db):
    entregar_missao(prof, liga, ana_mg, db, 1)
    qualidade = sum(x["valor"] for x in gestao(ana_mg)["extrato"] if x["tipo"] == "qualidade")
    # Tarefas certas sem relatório: 3 dos 4 XP da missão (o relatório vale 1 XP na primeira)
    assert qualidade == round(economia.PAGAMENTO_QUALIDADE * 0.75, -3)


# ------------------------------------------------------------ mercado
def test_mercado_filtra_e_nao_revela_a_camada_verdadeira(ana_mg):
    tudo = ana_mg.web.get("aluno/carreira/mercado").json()
    assert tudo["total"] == 2000 and len(tudo["jogadores"]) == 50
    valores = [j["valor"] for j in tudo["jogadores"]]
    assert valores == sorted(valores, reverse=True)
    assert not {"atributos", "potencial", "propensao", "nota"} & set(tudo["jogadores"][0])
    goleiros = ana_mg.web.get("aluno/carreira/mercado?posicao=GOL&idade_maxima=23&valor_maximo=300000").json()
    assert goleiros["total"] > 0
    assert all(j["posicao"] == "GOL" and j["idade"] <= 23 and j["valor"] <= 300_000 for j in goleiros["jogadores"])


def test_contratar_e_vender(prof, liga, ana_mg, db):
    barato = ana_mg.web.get("aluno/carreira/mercado?valor_maximo=200000").json()["jogadores"][0]
    g = ana_mg.web.post(f"aluno/carreira/mercado/{barato['id']}").json()
    assert g["caixa"] == economia.CAIXA_INICIAL - barato["valor"]
    novo = next(j for j in g["elenco"] if j["base_id"] == barato["id"])
    assert novo["origem"] == "mercado" and len(g["elenco"]) == 19
    assert ana_mg.web.post(f"aluno/carreira/mercado/{barato['id']}").json()["erro"] == "ja_contratado"
    lista = ana_mg.web.get("aluno/carreira/mercado?valor_maximo=200000").json()["jogadores"]
    assert all(j["id"] != barato["id"] for j in lista)

    caro = ana_mg.web.get("aluno/carreira/mercado").json()["jogadores"][0]
    assert ana_mg.web.post(f"aluno/carreira/mercado/{caro['id']}").json()["erro"] == "sem_analise"
    texto = "Analisado no notebook: o melhor da base, mas caro demais para o caixa de agora."
    ana_mg.colab.post("colab/carreira/scouting", json={"alvos": [caro["id"]], "texto": texto})
    assert ana_mg.web.post(f"aluno/carreira/mercado/{caro['id']}").json()["erro"] == "caixa_insuficiente"

    antes = g["caixa"]
    g = ana_mg.web.post(f"aluno/carreira/elenco/{novo['id']}/vender").json()
    assert g["caixa"] == antes + round(barato["valor"] * 0.5, -3) and len(g["elenco"]) == 18

    # Com 16 jogadores não dá para vender mais
    for j in [j for j in g["elenco"] if j["posicao"] != "GOL"][:2]:
        g = ana_mg.web.post(f"aluno/carreira/elenco/{j['id']}/vender").json()
    assert len(g["elenco"]) == 16
    resto = next(j for j in g["elenco"] if j["posicao"] != "GOL")
    assert ana_mg.web.post(f"aluno/carreira/elenco/{resto['id']}/vender").json()["erro"] == "elenco_minimo"
    conferir_caixa(db)


def test_mesmo_jogador_em_dois_universos(prof, liga, ana_mg, db):
    bia = Aluno(liga["codigo"], clube="Raio Verde", nome="Bia Lima")
    bia.web.post("aluno/carreira", json={"estado": "BA"})
    alvo = ana_mg.web.get("aluno/carreira/mercado?valor_maximo=150000").json()["jogadores"][0]["id"]
    assert ana_mg.web.post(f"aluno/carreira/mercado/{alvo}").status_code == 200
    assert bia.web.post(f"aluno/carreira/mercado/{alvo}").status_code == 200
    assert db.scalar(select(func.count(Jogador.id)).where(Jogador.base_id == alvo)) == 2


# ------------------------------------------------------------ departamentos
def test_departamentos(ana_mg, db):
    g = ana_mg.web.post("aluno/carreira/departamentos/estadio").json()
    assert next(d for d in g["departamentos"] if d["nome"] == "estadio")["nivel"] == 2
    assert g["caixa"] == economia.CAIXA_INICIAL - economia.CUSTO_NIVEL[2]
    assert ana_mg.web.post("aluno/carreira/departamentos/estadio").json()["erro"] == "caixa_insuficiente"
    assert ana_mg.web.post("aluno/carreira/departamentos/cantina").json()["erro"] == "nao_encontrado"
    universo = db.get(Universo, 1)
    universo.caixa = 10_000_000
    db.commit()
    for _ in range(3):
        ana_mg.web.post("aluno/carreira/departamentos/estadio")
    assert ana_mg.web.post("aluno/carreira/departamentos/estadio").json()["erro"] == "nivel_maximo"


def test_fim_de_fase_traz_jovem_da_base(prof, liga, ana_mg, db):
    for numero in range(1, 6):
        entregar_missao(prof, liga, ana_mg, db, numero, certas=False)
    g = gestao(ana_mg)
    assert len(g["elenco"]) == 19 and sum(j["origem"] == "base" for j in g["elenco"]) == 1
    assert sum(x["tipo"] == "salarios" for x in g["extrato"]) == 5
    conferir_caixa(db)


def test_entrega_atrasada_paga_metade(prof, liga, ana_mg, db):
    abrir(prof, liga)
    codigos = [t["codigo"] for t in ana_mg.web.get("aluno/atividade").json()["tarefas"]]
    for codigo in codigos[:-1]:
        ana_mg.enviar(codigo, "errado")
    # Simula a missão já fechada quando a última tarefa chega (o fluxo novo de missões vem na etapa 5)
    rodada = db.scalar(select(Rodada))
    rodada.status = StatusRodada.FECHADA
    pacote = db.scalar(select(Pacote))
    for t in pacote.tarefas:
        t.tentativas = max(t.tentativas, 1)
    carreira.registrar_entrega(db, db.get(ModeloAluno, pacote.aluno_id), pacote)
    db.commit()
    entrega = next(x for x in gestao(ana_mg)["extrato"] if x["tipo"] == "entrega")
    assert entrega["valor"] == economia.PAGAMENTO_ENTREGA * economia.FATOR_ATRASO
    assert "atraso" in entrega["descricao"]
