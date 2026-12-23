"""Missão 9: KNN. Os jogadores mais parecidos com um titular, a posição prevista e o efeito da padronização."""

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler

from app.modulos import mercado
from app.modulos.base import Contexto, Dados, Gabarito, Indefinida

X = ["gols_90", "assistencias_90", "passes_90", "desarmes_90", "taxa_passe"]
SEM_POSICAO = 25


def gerar(ctx: Contexto) -> Dados:
    cadastro, temporadas, _ = mercado.amostra(ctx)
    t = mercado.por_90(cadastro, temporadas)
    t = t[(t["minutos"] >= mercado.MINUTOS_MINIMOS) & (t["posicao"] != "GOL")].copy()
    for c in X:
        t[c] = t[c].round(3)
    t = t[["id", "nome", "posicao", "idade", "altura_cm", *X]].reset_index(drop=True)
    jovens = t.sample(SEM_POSICAO, random_state=int(ctx.rng.integers(2**31)))
    observados = t.drop(jovens.index).reset_index(drop=True)
    return Dados({"observados": observados, "sem_posicao": jovens.drop(columns="posicao").reset_index(drop=True)})


def decisao(dados: Dados) -> list:
    return []


def _o(d: Dados) -> pd.DataFrame:
    return d.tabelas["observados"]


def _matriz(d: Dados, padronizar: bool = True) -> np.ndarray:
    x = _o(d)[X].to_numpy(float)
    return StandardScaler().fit_transform(x) if padronizar else x


def _titular(d: Dados, rng) -> tuple[int, dict]:
    i = int(rng.integers(len(_o(d))))
    linha = _o(d).iloc[i]
    return i, {"id": int(linha["id"]), "nome": linha["nome"]}


def _vizinhos(d: Dados, i: int, padronizar: bool = True, mascara=None) -> tuple[np.ndarray, np.ndarray]:
    """Posições das linhas e distâncias, do mais perto ao mais longe, sem o próprio jogador. Empates: indefinida."""
    m = _matriz(d, padronizar)
    dist = np.linalg.norm(m - m[i], axis=1)
    dist[i] = np.inf
    if mascara is not None:
        dist[~mascara] = np.inf
    ordem = np.argsort(dist, kind="stable")
    return ordem, dist[ordem]


def _sem_empate(dist: np.ndarray, n: int) -> None:
    if np.any(np.diff(dist[: n + 1]) < 1e-6):
        raise Indefinida


def mais_parecido(d: Dados, rng) -> Gabarito:
    i, textos = _titular(d, rng)
    ordem, dist = _vizinhos(d, i)
    _sem_empate(dist, 1)
    sem = _vizinhos(d, i, False)[0][0]
    certo = int(_o(d)["id"].iloc[ordem[0]])
    comuns = [(int(_o(d)["id"].iloc[sem]), "Esse é o mais parecido sem padronizar. Padronize antes.")]
    return Gabarito(certo, textos=textos, erros_comuns=[c for c in comuns if c[0] != certo])


def tres_parecidos(d: Dados, rng) -> Gabarito:
    i, textos = _titular(d, rng)
    ordem, dist = _vizinhos(d, i)
    _sem_empate(dist, 3)
    return Gabarito([int(v) for v in _o(d)["id"].iloc[ordem[:3]]], textos=textos)


def distancia_mais_parecido(d: Dados, rng) -> Gabarito:
    i, textos = _titular(d, rng)
    return Gabarito(round(float(_vizinhos(d, i)[1][0]), 2), textos=textos)


def parecido_mesma_posicao(d: Dados, rng) -> Gabarito:
    i, textos = _titular(d, rng)
    mascara = (_o(d)["posicao"] == _o(d)["posicao"].iloc[i]).to_numpy()
    ordem, dist = _vizinhos(d, i, mascara=mascara)
    _sem_empate(dist, 1)
    return Gabarito(int(_o(d)["id"].iloc[ordem[0]]), textos=textos)


def _classificador(d: Dados, k: int):
    scaler = StandardScaler().fit(_o(d)[X])
    modelo = KNeighborsClassifier(n_neighbors=k).fit(scaler.transform(_o(d)[X]), _o(d)["posicao"])
    return modelo.predict(scaler.transform(d.tabelas["sem_posicao"][X]))


def _k(rng) -> int:
    return int(rng.choice([3, 5, 7]))


def posicao_prevista(d: Dados, rng) -> Gabarito:
    k = _k(rng)
    j = int(rng.integers(SEM_POSICAO))
    previstas = _classificador(d, k)
    return Gabarito(str(previstas[j]), textos={"k": k, "id": int(d.tabelas["sem_posicao"]["id"].iloc[j])})


def quantos_na_posicao_prevista(d: Dados, rng) -> Gabarito:
    k, p = _k(rng), str(rng.choice(["ZAG", "LAT", "VOL", "MEI", "ATA"]))
    certo = int((_classificador(d, k) == p).sum())
    return Gabarito(certo, textos={"k": k, "posicao": f"{mercado.NOMES_POSICAO[p]} ({p})"})


def _acuracia(d: Dados, semente: int, k: int, padronizar: bool = True) -> float:
    xt, xv, yt, yv = train_test_split(_o(d)[X], _o(d)["posicao"], test_size=0.3, random_state=semente)
    if padronizar:
        s = StandardScaler().fit(xt)
        xt, xv = s.transform(xt), s.transform(xv)
    return float(KNeighborsClassifier(n_neighbors=k).fit(xt, yt).score(xv, yv))


def acuracia_knn(d: Dados, rng) -> Gabarito:
    semente, k = int(rng.integers(1, 100)), _k(rng)
    return Gabarito(round(_acuracia(d, semente, k), 2), textos={"semente": semente, "k": k})


def melhor_k(d: Dados, rng) -> Gabarito:
    semente, ks = int(rng.integers(1, 100)), [1, 3, 5, 9, 15]
    notas = {k: _acuracia(d, semente, k) for k in ks}
    melhor = max(notas.values())
    certos = [k for k, v in notas.items() if abs(v - melhor) < 1e-9]
    return Gabarito(certos[0], aceitos=certos, textos={"semente": semente, "ks": ", ".join(map(str, ks))})


def sem_padronizar_parecido(d: Dados, rng) -> Gabarito:
    i, textos = _titular(d, rng)
    ordem, dist = _vizinhos(d, i, False)
    _sem_empate(dist, 1)
    certo = int(_o(d)["id"].iloc[ordem[0]])
    pad = int(_o(d)["id"].iloc[_vizinhos(d, i)[0][0]])
    comuns = [(pad, "Esse é o mais parecido depois de padronizar. Aqui é sem padronizar.")]
    return Gabarito(certo, textos=textos, erros_comuns=[c for c in comuns if c[0] != certo])


def mudam_com_padronizacao(d: Dados, rng) -> Gabarito:
    i, textos = _titular(d, rng)
    (a, da), (b, db) = _vizinhos(d, i), _vizinhos(d, i, False)
    _sem_empate(da, 5)
    _sem_empate(db, 5)
    return Gabarito(len(set(a[:5]) & set(b[:5])), textos=textos)


def ganho_padronizacao(d: Dados, rng) -> Gabarito:
    semente, k = int(rng.integers(1, 100)), _k(rng)
    ganho = _acuracia(d, semente, k) - _acuracia(d, semente, k, False)
    return Gabarito(round(ganho, 2), textos={"semente": semente, "k": k})


def distancia_sem_padronizar(d: Dados, rng) -> Gabarito:
    return Gabarito(str(_o(d)[X].std().idxmax()))
