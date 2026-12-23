"""Missão 14: a janela final. Montar o melhor trio no orçamento com o rendimento previsto, e o que se perde sem análise."""

from itertools import combinations, product

import numpy as np
import pandas as pd

from app.modulos import mercado
from app.modulos.base import Contexto, Dados, Gabarito, Indefinida

OPCOES = 40
ERRO_ANALISE = 2.5  # o departamento acerta, mas não exatamente


def gerar(ctx: Contexto) -> Dados:
    cadastro, _, verdade = mercado.amostra(ctx)
    t = cadastro.merge(verdade, on="id")
    t = t[(t["valor"] >= 50_000) & (t["posicao"] != "GOL")]
    t = t.sample(OPCOES, random_state=int(ctx.rng.integers(2**31))).sort_values("id").copy()
    t["rendimento_previsto"] = (t["nota"] + ctx.rng.normal(0, ERRO_ANALISE, len(t))).round(1)
    colunas = ["id", "nome", "posicao", "idade", "reputacao", "valor", "rendimento_previsto"]
    return Dados({"opcoes": t[colunas].reset_index(drop=True)})


def decisao(dados: Dados) -> list:
    return []


def _o(d: Dados) -> pd.DataFrame:
    return d.tabelas["opcoes"]


def _orcamento(d: Dados, rng, n: int = 3) -> int:
    """Um orçamento que obriga a escolher: entre 25% e 45% do que custariam os n mais caros."""
    caros = _o(d)["valor"].nlargest(n).sum()
    return int(round(caros * float(rng.uniform(0.25, 0.45)), -4))


def _melhor(df: pd.DataFrame, grupos, orcamento: int, coluna: str = "rendimento_previsto") -> tuple:
    valor, alvo, ids = df["valor"].to_numpy(), df[coluna].to_numpy(float), df["id"].to_numpy()
    melhores: list = []
    for combo in grupos:
        c = list(combo)
        if valor[c].sum() <= orcamento:
            melhores.append((round(float(alvo[c].sum()), 6), c))
    if len(melhores) < 2:
        raise Indefinida
    melhores.sort(key=lambda m: m[0], reverse=True)
    if melhores[0][0] - melhores[1][0] < 1e-6:
        raise Indefinida
    return sorted(int(ids[i]) for i in melhores[0][1]), melhores[0][1]


def _trio(d: Dados, orcamento: int, coluna: str = "rendimento_previsto") -> tuple:
    return _melhor(_o(d), combinations(range(len(_o(d))), 3), orcamento, coluna)


def melhor_trio(d: Dados, rng) -> Gabarito:
    orcamento = _orcamento(d, rng)
    return Gabarito(_trio(d, orcamento)[0], textos={"orcamento": mercado.reais(orcamento)})


def melhor_trio_posicoes(d: Dados, rng) -> Gabarito:
    o = _o(d)
    grupos = [np.flatnonzero(o["posicao"].to_numpy() == p) for p in ("ZAG", "MEI", "ATA")]
    if any(len(g) == 0 for g in grupos):
        raise Indefinida
    orcamento = _orcamento(d, rng)
    return Gabarito(_melhor(o, product(*grupos), orcamento)[0], textos={"orcamento": mercado.reais(orcamento)})


def melhor_dupla_jovem(d: Dados, rng) -> Gabarito:
    idade = int(rng.choice([22, 23, 24]))
    o = _o(d)
    jovens = np.flatnonzero(o["idade"].to_numpy() <= idade)
    orcamento = _orcamento(d, rng, 2)
    ids = _melhor(o, combinations(jovens, 2), orcamento)[0]
    return Gabarito(ids, textos={"orcamento": mercado.reais(orcamento), "idade": idade})


def soma_do_melhor_trio(d: Dados, rng) -> Gabarito:
    orcamento = _orcamento(d, rng)
    _, linhas = _trio(d, orcamento)
    return Gabarito(
        round(float(_o(d)["rendimento_previsto"].iloc[linhas].sum()), 1), textos={"orcamento": mercado.reais(orcamento)}
    )


def melhor_custo_beneficio(d: Dados, rng) -> Gabarito:
    minimo = int(rng.choice([50, 55, 60]))
    o = _o(d)
    f = o[o["rendimento_previsto"] >= minimo].set_index("nome")
    if f.empty:
        raise Indefinida
    certos = mercado.empates((f["rendimento_previsto"] / (f["valor"] / 1_000_000)).round(6))
    return Gabarito(certos[0], aceitos=certos, textos={"minimo": minimo})


def sobra_do_orcamento(d: Dados, rng) -> Gabarito:
    orcamento = _orcamento(d, rng)
    _, linhas = _trio(d, orcamento)
    return Gabarito(int(orcamento - _o(d)["valor"].iloc[linhas].sum()), textos={"orcamento": mercado.reais(orcamento)})


def baratos_e_bons(d: Dados, rng) -> Gabarito:
    teto, minimo = int(rng.choice([200_000, 300_000, 500_000])), int(rng.choice([45, 50, 55]))
    o = _o(d)
    return Gabarito(int(((o["valor"] <= teto) & (o["rendimento_previsto"] >= minimo)).sum()),
                    textos={"teto": mercado.reais(teto), "minimo": minimo})  # fmt: skip


def melhor_por_posicao(d: Dados, rng) -> Gabarito:
    p = str(rng.choice(["ZAG", "LAT", "VOL", "MEI", "ATA"]))
    o = _o(d)
    da_posicao = o[o["posicao"] == p]
    if len(da_posicao) < 2:
        raise Indefinida
    orcamento = int(round(float(da_posicao["valor"].median()), -4))
    f = da_posicao[da_posicao["valor"] <= orcamento].set_index("nome")["rendimento_previsto"]
    if f.empty:
        raise Indefinida
    certos = mercado.empates(f)
    return Gabarito(certos[0], aceitos=certos,
                    textos={"orcamento": mercado.reais(orcamento), "posicao": mercado.nome_posicao(p)})  # fmt: skip


def trio_pela_reputacao(d: Dados, rng) -> Gabarito:
    orcamento = _orcamento(d, rng)
    return Gabarito(_trio(d, orcamento, "reputacao")[0], textos={"orcamento": mercado.reais(orcamento)})


def perda_sem_analise(d: Dados, rng) -> Gabarito:
    orcamento = _orcamento(d, rng)
    r = _o(d)["rendimento_previsto"]
    _, analise = _trio(d, orcamento)
    _, fama = _trio(d, orcamento, "reputacao")
    return Gabarito(
        round(float(r.iloc[analise].sum() - r.iloc[fama].sum()), 1), textos={"orcamento": mercado.reais(orcamento)}
    )


def em_comum(d: Dados, rng) -> Gabarito:
    orcamento = _orcamento(d, rng)
    a, b = _trio(d, orcamento)[0], _trio(d, orcamento, "reputacao")[0]
    return Gabarito(len(set(a) & set(b)), textos={"orcamento": mercado.reais(orcamento)})


def reputacao_engana(d: Dados, rng) -> Gabarito:
    margem = int(rng.choice([2, 3, 5]))
    diferenca = (_o(d)["rendimento_previsto"] - _o(d)["reputacao"]).round(6)
    if np.any(np.abs(diferenca - margem) < 1e-6):
        raise Indefinida
    return Gabarito(int((diferenca >= margem).sum()), textos={"margem": margem})
