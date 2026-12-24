"""Modo carreira, etapa 4: scouting pelo Colab (base por nível, relatórios, análise exigida e constância)."""

import io

import pandas as pd
import pytest
from sqlalchemy import select

from app.carreira import economia, jogadores, mercado, scouting
from app.modelos import LancamentoCarreira, Liga, Universo
from tests import test_atividades
from tests.test_carreira_universo import entregar_missao

liga = test_atividades.liga
ana = test_atividades.ana
JUSTIFICATIVA = "Volantes com mais desarmes por 90 minutos e preço abaixo da média da posição."


@pytest.fixture
def ana_mg(prof, liga, ana):
    assert ana.web.post("aluno/carreira", json={"estado": "MG"}).status_code == 201
    return ana


def tabela(aluno, nome) -> pd.DataFrame:
    r = aluno.colab.get(f"colab/carreira/dados/{nome}")
    assert r.status_code == 200, r.text
    return pd.read_csv(io.StringIO(r.text))


def nivel_scouting(db, nivel):
    universo = db.get(Universo, 1)
    universo.departamentos = {**universo.departamentos, "scouting": nivel}
    db.commit()


def scout(aluno, alvos, texto=JUSTIFICATIVA):
    return aluno.colab.post("colab/carreira/scouting", json={"alvos": alvos, "texto": texto})


# ------------------------------------------------------------ dados por nível
def test_sem_estado_nao_ha_carreira(ana):
    assert ana.colab.get("colab/carreira").json()["erro"] == "sem_universo"


def test_nivel_1_mostra_pouco_e_com_ruido(ana_mg, db):
    info = ana_mg.colab.get("colab/carreira").json()
    assert (info["nivel_scouting"], info["nivel_efetivo"], info["sequencia"]) == (1, 1, 0)
    base = tabela(ana_mg, "mercado")
    assert list(base.columns) == scouting.CADASTRO and len(base) == jogadores.TAMANHO
    temps = tabela(ana_mg, "temporadas")
    assert set(temps["temporada"]) == {jogadores.TEMPORADAS}  # só a última temporada
    assert list(temps.columns) == ["id", "temporada", *scouting.CONTAGENS_BASICAS]
    verdade = {a.jogador.id: a.historico[-1]["gols"] for a in mercado.base(db.get(Liga, 1))}
    diferentes = sum(verdade[i] != g for i, g in zip(temps["id"], temps["gols"], strict=True))
    assert diferentes > 100  # o olheiro de nível 1 erra bastante
    assert tabela(ana_mg, "temporadas").equals(temps)  # sempre o mesmo erro: não adianta baixar de novo


def test_niveis_altos_mostram_mais_e_erram_menos(ana_mg, db):
    nivel_scouting(db, 3)
    base, temps = tabela(ana_mg, "mercado"), tabela(ana_mg, "temporadas")
    assert {"altura_cm", "peso_kg", "pe"} <= set(base.columns)
    assert {"passes", "desarmes", "lesoes"} <= set(temps.columns) and set(temps["temporada"]) == {1, 2, 3}
    assert (temps["passes_certos"] <= temps["passes"]).all()

    nivel_scouting(db, 5)
    base, temps = tabela(ana_mg, "mercado"), tabela(ana_mg, "temporadas")
    assert "potencial_estimado" in base.columns
    verdade = {(a.jogador.id, h["temporada"]): h["gols"] for a in mercado.base(db.get(Liga, 1)) for h in a.historico}
    assert all(verdade[(i, t)] == g for i, t, g in zip(temps["id"], temps["temporada"], temps["gols"], strict=True))


def test_meu_elenco(ana_mg):
    elenco = tabela(ana_mg, "elenco")
    assert len(elenco) == 18 and {"valor", "salario", "posicao"} <= set(elenco.columns)
    assert "atributos" not in elenco.columns
    assert ana_mg.colab.get("colab/carreira/dados/segredo").json()["erro"] == "nao_encontrado"


# ------------------------------------------------------------ relatórios e contratações
def test_relatorio_destrava_contratacao_cara(ana_mg, db):
    assert scout(ana_mg, []).status_code == 422
    assert scout(ana_mg, [99999]).json()["erro"] == "alvos_invalidos"
    assert scout(ana_mg, [1], "curto").json()["erro"] == "relatorio_curto"

    caro = next(a for a in mercado.base(db.get(Liga, 1)) if 600_000 < a.valor < 1_000_000 and a.jogador.id != 2)
    universo = db.get(Universo, 1)
    universo.caixa = 5_000_000
    db.commit()
    assert ana_mg.web.post(f"aluno/carreira/mercado/{caro.jogador.id}").json()["erro"] == "sem_analise"
    assert scout(ana_mg, [caro.jogador.id, 2, 2]).json()["alvos"] == [caro.jogador.id, 2]
    lista = ana_mg.web.get(f"aluno/carreira/mercado?nome={caro.jogador.nome}").json()["jogadores"]
    assert lista[0]["analisado"] is True
    assert ana_mg.web.post(f"aluno/carreira/mercado/{caro.jogador.id}").status_code == 200
    relatorios = ana_mg.web.get("aluno/carreira/clube").json()["scouting"]
    assert relatorios[0]["texto"] == JUSTIFICATIVA and relatorios[0]["alvos"][0]["nome"] == caro.jogador.nome


def test_constancia_paga_e_melhora_o_nivel(prof, liga, ana_mg, db):
    def constancias():
        db.expire_all()
        consulta = select(LancamentoCarreira).where(LancamentoCarreira.tipo == "constancia")
        return db.scalars(consulta).all()

    scout(ana_mg, [1])
    entregar_missao(prof, liga, ana_mg, db, 1)
    assert [c.valor for c in constancias()] == [scouting.BONUS_CONSTANCIA]
    entregar_missao(prof, liga, ana_mg, db, 2)  # sem relatório desde a missão 1: nada
    assert len(constancias()) == 1
    assert ana_mg.colab.get("colab/carreira").json()["sequencia"] == 0

    for numero in (3, 4, 5):
        scout(ana_mg, [numero])
        entregar_missao(prof, liga, ana_mg, db, numero)
    info = ana_mg.colab.get("colab/carreira").json()
    assert len(constancias()) == 4 and info["sequencia"] == 3
    assert (info["nivel_scouting"], info["nivel_efetivo"]) == (1, 2)  # a sequência vale um nível a mais
    assert economia.nivel(db.get(Universo, 1), "scouting") == 1
