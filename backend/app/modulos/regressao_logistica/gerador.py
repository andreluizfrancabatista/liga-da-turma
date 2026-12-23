"""Missão 8: regressão logística. Quem vai se lesionar na próxima temporada, conferido com o que acontece de verdade."""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from app.modulos import mercado
from app.modulos.base import Contexto, Dados, Gabarito, Indefinida

LESOES = ["lesoes_t1", "lesoes_t2", "lesoes_t3"]
NUMEROS = ["idade", "peso_kg", "jogos", "minutos", *LESOES]
CONJUNTOS = [LESOES, ["lesoes_t3"], ["minutos", *LESOES]]
FRACAO_TREINO = 0.6


def proxima_lesao(rng, propensao) -> np.ndarray:
    """Lesão que tira o jogador de vários jogos na próxima temporada. Depende da propensão (camada verdadeira)."""
    chance = 1 / (1 + np.exp(-(3.5 * np.asarray(propensao, float) - 2.0)))
    return (rng.random(len(chance)) < chance).astype(int)


def gerar(ctx: Contexto) -> Dados:
    cadastro, temporadas, verdade = mercado.amostra(ctx)
    somas = temporadas.groupby("id", as_index=False)[["jogos", "minutos"]].sum()
    por = temporadas.pivot(index="id", columns="temporada", values="lesoes")
    por.columns = [f"lesoes_t{c}" for c in por.columns]
    t = cadastro[["id", "nome", "posicao", "idade", "peso_kg"]].merge(somas, on="id").merge(por.reset_index(), on="id")
    t["lesionou"] = proxima_lesao(ctx.rng, verdade.set_index("id").loc[t["id"], "propensao"])
    sorteio = ctx.rng.random(len(t)) < FRACAO_TREINO
    historico, candidatos = t[sorteio], t[~sorteio]
    return Dados(
        {
            "historico": historico.reset_index(drop=True),
            "candidatos": candidatos.drop(columns="lesionou").reset_index(drop=True),
        },
        {"lesoes_candidatos": candidatos["lesionou"].to_numpy()},
    )


def decisao(dados: Dados) -> list:
    return []


def _h(d: Dados) -> pd.DataFrame:
    return d.tabelas["historico"]


def _logistica(df: pd.DataFrame, colunas: list[str]) -> LogisticRegression:
    return LogisticRegression(max_iter=1000).fit(df[colunas], df["lesionou"])


def _conjunto(rng) -> list[str]:
    return CONJUNTOS[int(rng.integers(len(CONJUNTOS)))]


def _texto(colunas: list[str]) -> str:
    nomes = [f"`{c}`" for c in colunas]
    return nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]


def _r(x) -> float:
    return round(float(x), 2)


def acuracia_treino(d: Dados, rng) -> Gabarito:
    c, h = _conjunto(rng), _h(d)
    return Gabarito(_r(_logistica(h, c).score(h[c], h["lesionou"])), textos={"colunas": _texto(c)})


def acuracia_validacao(d: Dados, rng) -> Gabarito:
    semente, h = int(rng.integers(1, 100)), _h(d)
    xt, xv, yt, yv = train_test_split(h[LESOES], h["lesionou"], test_size=0.3, random_state=semente)
    return Gabarito(_r(LogisticRegression(max_iter=1000).fit(xt, yt).score(xv, yv)), textos={"semente": semente})


def probabilidade_um_jogador(d: Dados, rng) -> Gabarito:
    a, b, c = (int(v) for v in rng.integers(0, 4, 3))
    m = _logistica(_h(d), LESOES)
    p = m.predict_proba(pd.DataFrame([[a, b, c]], columns=LESOES))[0, 1]
    return Gabarito(_r(p), textos={"a": a, "b": b, "c": c})


def taxa_de_lesao(d: Dados, rng) -> Gabarito:
    fracoes = _h(d)["lesionou"].value_counts(normalize=True)
    return Gabarito(_r(fracoes.max()))


def _matriz(d: Dados, colunas: list[str], previsto=None) -> np.ndarray:
    h = _h(d)
    if previsto is None:
        previsto = _logistica(h, colunas).predict(h[colunas])
    return confusion_matrix(h["lesionou"], previsto, labels=[0, 1])


def falsos_negativos(d: Dados, rng) -> Gabarito:
    c = _conjunto(rng)
    m = _matriz(d, c)
    comuns = [(int(m[0, 1]), "Esses são os falsos positivos. Na matriz, a linha é o real e a coluna é o previsto.")]
    return Gabarito(int(m[1, 0]), textos={"colunas": _texto(c)}, erros_comuns=[x for x in comuns if x[0] != m[1, 0]])


def falsos_positivos(d: Dados, rng) -> Gabarito:
    c = _conjunto(rng)
    m = _matriz(d, c)
    comuns = [(int(m[1, 0]), "Esses são os falsos negativos. Na matriz, a linha é o real e a coluna é o previsto.")]
    return Gabarito(int(m[0, 1]), textos={"colunas": _texto(c)}, erros_comuns=[x for x in comuns if x[0] != m[0, 1]])


def recall_lesao(d: Dados, rng) -> Gabarito:
    c = _conjunto(rng)
    m = _matriz(d, c)
    return Gabarito(_r(m[1, 1] / max(1, m[1].sum())), textos={"colunas": _texto(c)})


def limiar_mais_baixo(d: Dados, rng) -> Gabarito:
    limiar = float(rng.choice([0.3, 0.35, 0.4]))
    h = _h(d)
    p = _logistica(h, LESOES).predict_proba(h[LESOES])[:, 1]
    if np.any(np.abs(p - limiar) < 1e-6):
        raise Indefinida
    m = _matriz(d, LESOES, (p >= limiar).astype(int))
    return Gabarito(int(m[1, 0]), textos={"limiar": str(limiar).replace(".", ",")})


def referencia(historico: pd.DataFrame):
    """O modelo de referência das previsões (missões 8, 11 e 13 usam a mesma régua)."""
    modelo = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000))
    return modelo.fit(historico[NUMEROS], historico["lesionou"])


def _previsoes(d: Dados, rng, metrica: str) -> Gabarito:
    candidatos = d.tabelas["candidatos"]
    modelo = referencia(_h(d))
    if metrica in ("auc", "precisao_media"):
        ref, baseline = modelo.predict_proba(candidatos[NUMEROS])[:, 1], np.full(len(candidatos), 0.5)
    else:
        ref, baseline = modelo.predict(candidatos[NUMEROS]), np.full(len(candidatos), 1 if metrica == "f1" else 0)
    return mercado.gabarito_previsoes(metrica, candidatos["id"], d.oculto["lesoes_candidatos"], baseline, ref, rng)


def prever_acuracia_balanceada(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "acuracia_balanceada")


def prever_f1(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "f1")


def prever_auc(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "auc")


def prever_precisao_media(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "precisao_media")
