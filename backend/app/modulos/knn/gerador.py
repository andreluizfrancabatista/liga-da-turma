"""KNN: o problema de lesão do módulo 7 e o perfil dos jogadores, para achar parecidos."""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from app.modulos.base import Campo, Contexto, Dados, Gabarito, Indefinida, atuacoes, mais_altos
from app.modulos.regressao_logistica import gerador as logistica

PERFIL = ["gols_90", "finalizacoes_90", "passes_90", "desarmes_90", "sprints_90", "distancia_90"]
ATRIBUTOS = logistica.ATRIBUTOS
KS = [1, 3, 5, 7, 9, 11, 13, 15]


def perfil(ctx: Contexto) -> pd.DataFrame:
    """Números por 90 minutos de cada jogador de linha, somando todas as atuações."""
    a = atuacoes(ctx.partidas, ctx.clube_id, ctx.nomes)
    numeros = {j.id: (j.numero, j.posicao) for j in ctx.jogadores}
    soma = a.groupby(["jogador_id", "nome"])[
        ["minutos", "gols", "finalizacoes", "passes", "desarmes", "sprints", "distancia_km"]
    ].sum()
    soma = soma[soma["minutos"] >= 270].reset_index()
    tabela = pd.DataFrame(
        {
            "jogador_id": soma["jogador_id"],
            "numero": [numeros[i][0] for i in soma["jogador_id"]],
            "nome": soma["nome"],
            "posicao": [numeros[i][1] for i in soma["jogador_id"]],
            "minutos": soma["minutos"],
        }
    )
    for coluna, origem in zip(
        PERFIL, ["gols", "finalizacoes", "passes", "desarmes", "sprints", "distancia_km"], strict=True
    ):
        tabela[coluna] = (soma[origem] / soma["minutos"] * 90).round(3)
    return tabela[tabela["posicao"] != "GOL"].reset_index(drop=True)


def gerar(ctx: Contexto) -> Dados:
    dados = logistica.gerar(ctx)
    dados.tabelas.pop("triagem")
    dados.tabelas["perfil"] = perfil(ctx)
    return dados


def _padronizado(d: Dados) -> pd.DataFrame:
    p = d.tabelas["perfil"]
    return pd.DataFrame(StandardScaler().fit_transform(p[PERFIL]), index=p["nome"], columns=PERFIL)


def _distancias(tabela: pd.DataFrame, nome: str) -> pd.Series:
    return np.sqrt(((tabela - tabela.loc[nome]) ** 2).sum(axis=1)).drop(nome)


def _dois(d: Dados, rng) -> tuple[str, str]:
    nomes = list(d.tabelas["perfil"]["nome"])
    a, b = rng.choice(len(nomes), 2, replace=False)
    return nomes[a], nomes[b]


def _xy(d: Dados):
    h = d.tabelas["historico_lesoes"]
    return h[ATRIBUTOS], h["lesao"]


def _knn(k: int):
    return make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=k))


def _cv(modelo, d: Dados, metrica: str = "f1") -> float:
    return float(cross_val_score(modelo, *_xy(d), cv=5, scoring=metrica).mean())


# ------------------------------------------------------------ t1: escala e distância
def distancia_crua(d: Dados, rng) -> Gabarito:
    a, b = _dois(d, rng)
    p = d.tabelas["perfil"].set_index("nome")[PERFIL]
    return Gabarito(
        round(float(np.sqrt(((p.loc[a] - p.loc[b]) ** 2).sum())), 5),
        textos={"a": a, "b": b},
        erros_comuns=[
            (
                round(float(_distancias(_padronizado(d), a)[b]), 5),
                "Essa é a distância depois de padronizar. A pergunta pede os valores originais.",
            )
        ],
    )


def distancia_padronizada(d: Dados, rng) -> Gabarito:
    a, b = _dois(d, rng)
    p = d.tabelas["perfil"].set_index("nome")[PERFIL]
    return Gabarito(
        round(float(_distancias(_padronizado(d), a)[b]), 5),
        textos={"a": a, "b": b},
        erros_comuns=[
            (round(float(np.sqrt(((p.loc[a] - p.loc[b]) ** 2).sum())), 5), "Essa é a distância sem padronizar.")
        ],
    )


def mais_parecido(d: Dados, rng) -> Gabarito:
    nome = str(rng.choice(d.tabelas["perfil"]["nome"]))
    dist = _distancias(_padronizado(d), nome)
    ordem = dist.sort_values()
    if ordem.iloc[1] - ordem.iloc[0] < 0.01:
        raise Indefinida
    cru = _distancias(d.tabelas["perfil"].set_index("nome")[PERFIL], nome).idxmin()
    certo = ordem.index[0]
    erros = (
        [(cru, "Esse é o mais parecido sem padronizar: passes e distância dominam a conta.")] if cru != certo else []
    )
    return Gabarito(certo, textos={"nome": nome}, erros_comuns=erros)


def atributo_que_domina(d: Dados, rng) -> Gabarito:
    desvio = d.tabelas["perfil"][PERFIL].std()
    if desvio.sort_values().iloc[-1] - desvio.sort_values().iloc[-2] < 0.01:
        raise Indefinida
    return Gabarito(aceitos=mais_altos(desvio))


# ------------------------------------------------------------ t2: validação cruzada
def f1_knn(d: Dados, rng) -> Gabarito:
    k = int(rng.choice([5, 7, 9]))
    return Gabarito(round(_cv(_knn(k), d), 5), textos={"k": k})


def melhor_k(d: Dados, rng) -> Gabarito:
    notas = {k: _cv(_knn(k), d, "balanced_accuracy") for k in KS}
    ordem = sorted(notas.values(), reverse=True)
    if ordem[0] - ordem[1] < 0.005:
        raise Indefinida
    return Gabarito(max(notas, key=notas.get))


def knn_contra_logistica(d: Dados, rng) -> Gabarito:
    logist = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000))
    return Gabarito(round(_cv(logist, d) - _cv(_knn(5), d), 5))


def balanceada_sem_escala(d: Dados, rng) -> Gabarito:
    k = int(rng.choice([5, 9, 15]))
    com = _cv(_knn(k), d, "balanced_accuracy")
    sem = _cv(KNeighborsClassifier(n_neighbors=k), d, "balanced_accuracy")
    return Gabarito(
        round(com - sem, 5),
        textos={"k": k},
        erros_comuns=[(round(sem - com, 5), "O sinal está trocado: com escala menos sem escala.")],
    )


# ------------------------------------------------------------ t3: previsões
def prever_lesao_knn_f1(d: Dados, rng) -> Gabarito:
    return logistica.previsoes_de_lesao(d, rng, "f1")


def prever_lesao_knn_balanceada(d: Dados, rng) -> Gabarito:
    return logistica.previsoes_de_lesao(d, rng, "acuracia_balanceada")


def prever_lesao_knn_auc(d: Dados, rng) -> Gabarito:
    return logistica.previsoes_de_lesao(d, rng, "auc")


def prever_lesao_knn_precisao_media(d: Dados, rng) -> Gabarito:
    return logistica.previsoes_de_lesao(d, rng, "precisao_media")


# ------------------------------------------------------------ decisão
def decisao(d: Dados) -> list[Campo]:
    """Quem poupar (como no módulo 7) e quem substitui o meia com mais minutos, pelo perfil padronizado."""
    p = d.tabelas["perfil"]
    titular = p[p["posicao"] == "MEI"].sort_values("minutos", ascending=False)["nome"].iloc[0]
    dist = _distancias(_padronizado(d), titular)
    ids = dict(zip(p["nome"], p["jogador_id"], strict=True))
    valores = {str(ids[n]): -float(v) for n, v in dist.items()}
    opcoes = [
        (str(ids[n]), f"{n} ({pos})") for n, pos in sorted(zip(p["nome"], p["posicao"], strict=True)) if n in dist
    ]
    substituto = Campo("substituto", opcoes, valores, neutro=float(np.mean(list(valores.values()))))
    return [logistica.poupar(d), substituto]
