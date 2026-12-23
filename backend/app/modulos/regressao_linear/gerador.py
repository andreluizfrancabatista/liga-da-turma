"""Missão 7: regressão linear. Qual reputação os números justificam, e quem o mercado subestima."""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from app.modulos import mercado
from app.modulos.base import Contexto, Dados, Gabarito, Indefinida

COLUNAS = ["id", "nome", "posicao", "idade", "reputacao", "valor", "minutos", "gols", "assistencias", "passes",
           "desarmes"]  # fmt: skip
NUMEROS = ["minutos", "gols", "assistencias", "passes", "desarmes"]


def gerar(ctx: Contexto) -> Dados:
    cadastro, temporadas, _ = mercado.amostra(ctx)
    t = cadastro.merge(temporadas[temporadas["temporada"] == 3], on="id")
    t = t[t["minutos"] >= mercado.MINUTOS_MINIMOS][COLUNAS]
    return Dados({"observados": t.reset_index(drop=True)})


def decisao(dados: Dados) -> list:
    return []


def _o(d: Dados) -> pd.DataFrame:
    return d.tabelas["observados"]


def _modelo(df: pd.DataFrame, colunas: list[str]) -> LinearRegression:
    return LinearRegression().fit(df[colunas], df["reputacao"])


def _r(x) -> float:
    return round(float(x), 2)


def _pos(p: str) -> str:
    return f"{mercado.NOMES_POSICAO[p]}s ({p})"


def _residuos(d: Dados) -> pd.Series:
    o = _o(d)
    return pd.Series(o["reputacao"].to_numpy() - _modelo(o, NUMEROS).predict(o[NUMEROS]), index=o["nome"])


def _extremo(s: pd.Series, maior: bool) -> Gabarito:
    ordem = s.sort_values(ascending=not maior)
    if abs(ordem.iloc[0] - ordem.iloc[1]) < 0.05:
        raise Indefinida
    return Gabarito(str(ordem.index[0]))


def coef_minutos(d: Dados, rng) -> Gabarito:
    return Gabarito(_r(_modelo(_o(d), ["minutos"]).coef_[0] * 1000))


def coef_gols(d: Dados, rng) -> Gabarito:
    p = str(rng.choice(["MEI", "ATA"]))
    o = _o(d)[_o(d)["posicao"] == p]
    return Gabarito(_r(_modelo(o, ["gols"]).coef_[0]), textos={"posicao": _pos(p)})


def intercepto(d: Dados, rng) -> Gabarito:
    return Gabarito(_r(_modelo(_o(d), ["minutos", "gols"]).intercept_))


def previsao_um_jogador(d: Dados, rng) -> Gabarito:
    minutos, gols = int(rng.choice([1200, 1800, 2400, 3000])), int(rng.integers(0, 16))
    m = _modelo(_o(d), ["minutos", "gols"])
    certo = _r(m.predict(pd.DataFrame({"minutos": [minutos], "gols": [gols]}))[0])
    return Gabarito(certo, textos={"minutos": minutos, "gols": gols})


def r2_minutos(d: Dados, rng) -> Gabarito:
    o = _o(d)
    return Gabarito(_r(_modelo(o, ["minutos"]).score(o[["minutos"]], o["reputacao"])))


def r2_completo(d: Dados, rng) -> Gabarito:
    o = _o(d)
    return Gabarito(_r(_modelo(o, NUMEROS).score(o[NUMEROS], o["reputacao"])))


def ganho_r2(d: Dados, rng) -> Gabarito:
    coluna = str(rng.choice(["gols", "passes", "desarmes"]))
    o, um, dois = _o(d), ["minutos"], ["minutos", coluna]
    ganho = _modelo(o, dois).score(o[dois], o["reputacao"]) - _modelo(o, um).score(o[um], o["reputacao"])
    return Gabarito(_r(ganho), textos={"coluna": coluna})


def r2_posicao(d: Dados, rng) -> Gabarito:
    p = str(rng.choice(["LAT", "VOL", "MEI", "ATA"]))
    o, c = _o(d)[_o(d)["posicao"] == p], ["minutos", "gols", "assistencias"]
    return Gabarito(_r(_modelo(o, c).score(o[c], o["reputacao"])), textos={"posicao": _pos(p)})


def mais_subvalorizado(d: Dados, rng) -> Gabarito:
    return _extremo(_residuos(d), maior=False)


def subvalorizado_posicao(d: Dados, rng) -> Gabarito:
    p = str(rng.choice(mercado.POSICOES))
    r = _residuos(d)
    g = _extremo(r[(_o(d)["posicao"] == p).to_numpy()], maior=False)
    g.textos = {"posicao": _pos(p)}
    return g


def mais_supervalorizado(d: Dados, rng) -> Gabarito:
    return _extremo(_residuos(d), maior=True)


def quantos_baratos(d: Dados, rng) -> Gabarito:
    limite = int(rng.choice([5, 8, 10]))
    r = _residuos(d).to_numpy()
    if np.any(np.abs(r + limite) < 1e-6):
        raise Indefinida
    return Gabarito(int((r < -limite).sum()), textos={"limite": limite})
