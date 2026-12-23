"""Missão 12: K-means. Os perfis de jogador do mercado e o perfil que falta no elenco."""

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from app.modulos import mercado
from app.modulos.base import Contexto, Dados, Gabarito, Indefinida

X = ["gols_90", "assistencias_90", "passes_90", "desarmes_90", "taxa_passe"]
COLUNAS = ["id", "nome", "posicao", *X]
ELENCO = 14


def gerar(ctx: Contexto) -> Dados:
    cadastro, temporadas, _ = mercado.amostra(ctx)
    t = mercado.por_90(cadastro, temporadas)
    t = t[(t["minutos"] >= mercado.MINUTOS_MINIMOS) & (t["posicao"] != "GOL")].copy()
    for c in X:
        t[c] = t[c].round(3)
    # O elenco tem defensores e meias que pouco finalizam: falta um perfil de ataque
    pode = t[t["posicao"].isin(["ZAG", "LAT", "VOL"]) | ((t["posicao"] == "MEI") & (t["gols_90"] < 0.15))]
    elenco = pode.sample(ELENCO, random_state=int(ctx.rng.integers(2**31)))
    observados = t.drop(elenco.index)
    return Dados(
        {"observados": observados[COLUNAS].reset_index(drop=True), "elenco": elenco[COLUNAS].reset_index(drop=True)}
    )


def decisao(dados: Dados) -> list:
    return []


def _o(d: Dados) -> pd.DataFrame:
    return d.tabelas["observados"]


def _kmeans(d: Dados, k: int):
    scaler = StandardScaler().fit(_o(d)[X])
    modelo = KMeans(n_clusters=k, random_state=0, n_init=10).fit(scaler.transform(_o(d)[X]))
    return scaler, modelo


def _grupos(d: Dados, k: int) -> np.ndarray:
    return _kmeans(d, k)[1].labels_


def _k(rng, opcoes=(3, 4, 5)) -> int:
    return int(rng.choice(list(opcoes)))


def maior_grupo(d: Dados, rng) -> Gabarito:
    k = _k(rng)
    return Gabarito(int(np.bincount(_grupos(d, k)).max()), textos={"k": k})


def menor_grupo(d: Dados, rng) -> Gabarito:
    k = _k(rng)
    return Gabarito(int(np.bincount(_grupos(d, k), minlength=k).min()), textos={"k": k})


def inercia(d: Dados, rng) -> Gabarito:
    k = _k(rng)
    return Gabarito(round(float(_kmeans(d, k)[1].inertia_), 1), textos={"k": k})


def queda_inercia(d: Dados, rng) -> Gabarito:
    a = _k(rng, (2, 3, 4))
    queda = _kmeans(d, a)[1].inertia_ - _kmeans(d, a + 1)[1].inertia_
    return Gabarito(round(float(queda), 1), textos={"a": a, "b": a + 1})


def _do_maior(d: Dados, coluna: str) -> int:
    s = _o(d)[coluna]
    if (s == s.max()).sum() > 1:
        raise Indefinida
    return int(s.idxmax())


def grupo_do_artilheiro(d: Dados, rng) -> Gabarito:
    k = _k(rng)
    g = _grupos(d, k)
    return Gabarito(int((g == g[_do_maior(d, "gols_90")]).sum()), textos={"k": k})


def posicao_do_grupo(d: Dados, rng) -> Gabarito:
    k, coluna = _k(rng), str(rng.choice(["gols_90", "desarmes_90", "assistencias_90"]))
    g = _grupos(d, k)
    contagem = _o(d)[g == g[_do_maior(d, coluna)]]["posicao"].value_counts()
    certos = [str(p) for p in contagem[contagem == contagem.max()].index]
    return Gabarito(
        certos[0], aceitos=certos + [mercado.NOMES_POSICAO[p] for p in certos], textos={"k": k, "coluna": coluna}
    )


def media_do_grupo(d: Dados, rng) -> Gabarito:
    k, coluna = _k(rng), str(rng.choice(["gols_90", "desarmes_90", "passes_90"]))
    i = int(rng.integers(len(_o(d))))
    g = _grupos(d, k)
    media = float(_o(d)[g == g[i]][coluna].mean())
    return Gabarito(round(media, 2), textos={"k": k, "coluna": coluna, "id": int(_o(d)["id"].iloc[i])})


def grupo_de_um_jogador(d: Dados, rng) -> Gabarito:
    k = _k(rng)
    i = int(rng.integers(len(_o(d))))
    g = _grupos(d, k)
    return Gabarito(int((g == g[i]).sum()), textos={"k": k, "id": int(_o(d)["id"].iloc[i])})


def _faltam(d: Dados, k: int) -> tuple[np.ndarray, set]:
    scaler, modelo = _kmeans(d, k)
    do_elenco = set(modelo.predict(scaler.transform(d.tabelas["elenco"][X])).tolist())
    return modelo.labels_, set(range(k)) - do_elenco


def _um_que_falta(d: Dados, rng) -> tuple[int, np.ndarray, int]:
    for k in rng.permutation([3, 4, 5]):
        grupos, faltam = _faltam(d, int(k))
        if len(faltam) == 1:
            return int(k), grupos, faltam.pop()
    raise Indefinida


def perfil_que_falta(d: Dados, rng) -> Gabarito:
    k, grupos, falta = _um_que_falta(d, rng)
    return Gabarito(int((grupos == falta).sum()), textos={"k": k})


def posicao_que_falta(d: Dados, rng) -> Gabarito:
    k, grupos, falta = _um_que_falta(d, rng)
    contagem = _o(d)[grupos == falta]["posicao"].value_counts()
    certos = [str(p) for p in contagem[contagem == contagem.max()].index]
    return Gabarito(certos[0], aceitos=certos + [mercado.NOMES_POSICAO[p] for p in certos], textos={"k": k})


def reforco_do_perfil(d: Dados, rng) -> Gabarito:
    k, grupos, falta = _um_que_falta(d, rng)
    coluna = str(rng.choice(["gols_90", "assistencias_90"]))
    s = _o(d)[grupos == falta].set_index("nome")[coluna]
    certos = mercado.empates(s)
    return Gabarito(certos[0], aceitos=certos, textos={"k": k, "coluna": coluna})


def grupos_que_faltam(d: Dados, rng) -> Gabarito:
    k = _k(rng, (4, 5, 6))
    return Gabarito(len(_faltam(d, k)[1]), textos={"k": k})
