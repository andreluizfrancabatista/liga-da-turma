"""Missão 10: árvore de decisão. Que contratações renderam mais do que a reputação prometia."""

import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

from app.modulos import mercado
from app.modulos.base import Contexto, Dados, Gabarito, Indefinida

X = ["idade", "reputacao", "minutos", "gols_90", "assistencias_90", "desarmes_90", "taxa_passe"]
COLUNAS = ["id", "nome", "posicao", *X[:2], "valor", *X[2:]]
MARGEM = 2.0  # quanto a nota verdadeira precisa passar da reputação para ser bom negócio
FRACAO_HISTORICO = 0.7


def gerar(ctx: Contexto) -> Dados:
    cadastro, temporadas, verdade = mercado.amostra(ctx)
    t = mercado.por_90(cadastro, temporadas)
    t = t[t["minutos"] >= mercado.MINUTOS_MINIMOS].merge(verdade, on="id")
    for c in ("gols_90", "assistencias_90", "desarmes_90", "taxa_passe"):
        t[c] = t[c].round(3)
    t["bom_negocio"] = (t["nota"] - t["reputacao"] >= MARGEM).astype(int)
    sorteio = ctx.rng.random(len(t)) < FRACAO_HISTORICO
    negocios = t[sorteio][[*COLUNAS, "bom_negocio"]].reset_index(drop=True)
    candidatos = t[~sorteio][COLUNAS].reset_index(drop=True)
    return Dados({"negocios": negocios, "candidatos": candidatos})


def decisao(dados: Dados) -> list:
    return []


def _n(d: Dados) -> pd.DataFrame:
    return d.tabelas["negocios"]


def _arvore(df: pd.DataFrame, profundidade) -> DecisionTreeClassifier:
    return DecisionTreeClassifier(max_depth=profundidade, random_state=0).fit(df[X], df["bom_negocio"])


def raiz(d: Dados, rng) -> Gabarito:
    p = int(rng.choice([1, 2, 3]))
    return Gabarito(X[_arvore(_n(d), p).tree_.feature[0]], textos={"profundidade": p})


def limiar_raiz(d: Dados, rng) -> Gabarito:
    return Gabarito(round(float(_arvore(_n(d), 2).tree_.threshold[0]), 2))


def mais_importante(d: Dados, rng) -> Gabarito:
    imp = pd.Series(_arvore(_n(d), 4).feature_importances_, index=X)
    fora = str(imp.idxmax())
    resto = imp.drop(fora).sort_values(ascending=False)
    if resto.iloc[0] - resto.iloc[1] < 0.01:
        raise Indefinida
    return Gabarito(str(resto.index[0]), textos={"fora": f"`{fora}`"})


def folhas_bom_negocio(d: Dados, rng) -> Gabarito:
    arv = _arvore(_n(d), 3).tree_
    folhas = [v[0] for f, v in zip(arv.children_left, arv.value, strict=True) if f == -1]
    if any(abs(v[0] - v[1]) < 1e-9 for v in folhas):
        raise Indefinida
    return Gabarito(int(sum(v[1] > v[0] for v in folhas)))


def _partes(d: Dados, semente: int):
    return train_test_split(_n(d)[X], _n(d)["bom_negocio"], test_size=0.3, random_state=semente)


def _profundidade(rng) -> int:
    return int(rng.choice([2, 3, 4]))


def acuracia_da_arvore(d: Dados, rng) -> Gabarito:
    semente, p = int(rng.integers(1, 100)), _profundidade(rng)
    xt, xv, yt, yv = _partes(d, semente)
    m = DecisionTreeClassifier(max_depth=p, random_state=0).fit(xt, yt)
    return Gabarito(round(float(m.score(xv, yv)), 2), textos={"semente": semente, "profundidade": p})


def acuracia_no_treino(d: Dados, rng) -> Gabarito:
    p = int(rng.choice([2, 4, 6]))
    return Gabarito(
        round(float(_arvore(_n(d), p).score(_n(d)[X], _n(d)["bom_negocio"])), 2), textos={"profundidade": p}
    )


def decorar(d: Dados, rng) -> Gabarito:
    semente = int(rng.integers(1, 100))
    xt, xv, yt, yv = _partes(d, semente)
    m = DecisionTreeClassifier(max_depth=None, random_state=0).fit(xt, yt)
    return Gabarito(round(float(m.score(xt, yt) - m.score(xv, yv)), 2), textos={"semente": semente})


def melhor_profundidade(d: Dados, rng) -> Gabarito:
    semente = int(rng.integers(1, 100))
    xt, xv, yt, yv = _partes(d, semente)
    notas = {p: DecisionTreeClassifier(max_depth=p, random_state=0).fit(xt, yt).score(xv, yv) for p in range(1, 7)}
    melhor = max(notas.values())
    certos = [p for p, v in notas.items() if abs(v - melhor) < 1e-9]
    return Gabarito(certos[0], aceitos=certos, textos={"semente": semente})


def _marcados(d: Dados, profundidade: int = 3) -> pd.DataFrame:
    c = d.tabelas["candidatos"].copy()
    c["previsto"] = _arvore(_n(d), profundidade).predict(c[X])
    return c[c["previsto"] == 1]


def quantos_bons(d: Dados, rng) -> Gabarito:
    p = _profundidade(rng)
    return Gabarito(len(_marcados(d, p)), textos={"profundidade": p})


def bom_mais_barato(d: Dados, rng) -> Gabarito:
    p = str(rng.choice(["ZAG", "LAT", "VOL", "MEI", "ATA"]))
    m = _marcados(d)
    m = m[m["posicao"] == p].set_index("nome")["valor"]
    if m.empty:
        raise Indefinida
    certos = mercado.empates(m, maior=False)
    return Gabarito(certos[0], aceitos=certos, textos={"posicao": f"{mercado.NOMES_POSICAO[p]}s ({p})"})


def custo_dos_bons(d: Dados, rng) -> Gabarito:
    teto = int(rng.choice([300_000, 500_000, 1_000_000]))
    m = _marcados(d)
    return Gabarito(int(m.loc[m["valor"] <= teto, "valor"].sum()), textos={"teto": mercado.reais(teto)})


def bons_por_posicao(d: Dados, rng) -> Gabarito:
    m = _marcados(d)
    if m.empty:
        raise Indefinida
    contagem = m["posicao"].value_counts()
    certos = [str(p) for p in contagem[contagem == contagem.max()].index]
    return Gabarito(certos[0], aceitos=certos + [mercado.NOMES_POSICAO[p] for p in certos])
