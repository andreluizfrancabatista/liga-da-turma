"""K-means com o estilo de jogo dos times que enfrentaram o seu clube e o próximo adversário."""

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from app.modulos.base import Campo, Contexto, Dados, Gabarito, Indefinida, mais_altos

ATRIBUTOS = ["posse", "precisao_passe", "faltas", "desarmes", "bola_parada"]
COLUNAS = ["posse", "passes", "precisao_passe", "finalizacoes", "bola_parada", "faltas", "desarmes", "escanteios"]
FORMACOES = {
    "compacta": "4-4-2 compacto, esperando o adversário",
    "linhas_juntas": "4-5-1 com linhas juntas, sem espaço nas costas",
    "zaga_alta": "5-3-2 com três zagueiros altos",
    "saida_longa": "4-3-3 com saída em lançamentos",
}
CONTRA = {"posse": "compacta", "contra_ataque": "linhas_juntas", "bola_aerea": "zaga_alta", "pressao": "saida_longa"}


def gerar(ctx: Contexto) -> Dados:
    """Uma linha por fase de até 5 partidas de cada time. Assim a tabela tem linhas suficientes em ligas pequenas."""
    rng = ctx.rng
    vistas = {(p["temporada"], p["jornada"], p["mandante_id"]): p for p in ctx.partidas + ctx.partidas_adversario}
    linhas = []
    for chave in sorted(vistas):
        p = vistas[chave]
        for lado in ("mandante", "visitante"):
            e = p["estatisticas"][lado]
            chutes = [ev for ev in p["eventos"] if ev["tipo"] == "finalizacao" and ev["lado"] == lado]
            parada = sum(ev["origem"] in ("escanteio", "falta") for ev in chutes)
            linhas.append(
                {
                    "clube": p[f"{lado}_id"],
                    "posse": e["posse"],
                    "passes": e["passes"],
                    "precisao_passe": 100 * e["passes_certos"] / e["passes"],
                    "finalizacoes": e["finalizacoes"],
                    "bola_parada": 100 * parada / len(chutes) if chutes else 0.0,
                    "faltas": e["faltas"],
                    "desarmes": e["desarmes"],
                    "escanteios": e["escanteios"],
                }
            )
    por_jogo = pd.DataFrame(linhas)
    por_jogo["fase"] = por_jogo.groupby("clube").cumcount() // 5 + 1
    tabela = por_jogo.groupby(["clube", "fase"]).mean().round(2)
    tabela.insert(0, "partidas", por_jogo.groupby(["clube", "fase"]).size())
    tabela = tabela.reset_index()
    codigos = dict(zip(sorted(tabela["clube"].unique()), rng.permutation(tabela["clube"].nunique()) + 1, strict=True))
    tabela.insert(
        0,
        "quem",
        [
            "seu clube" if c == ctx.clube_id else "adversário" if c == ctx.adversario_id else "outro"
            for c in tabela["clube"]
        ],
    )
    tabela.insert(0, "time", [f"T{codigos[c]:02d}" for c in tabela["clube"]])
    tabela = tabela.drop(columns="clube").sort_values(["time", "fase"]).reset_index(drop=True)
    return Dados({"times": tabela[["time", "fase", "quem", "partidas", *COLUNAS]]}, {"estilo": ctx.estilo_adversario})


def _x(d: Dados) -> np.ndarray:
    return StandardScaler().fit_transform(d.tabelas["times"][ATRIBUTOS])


def _kmeans(d: Dados, k: int) -> KMeans:
    return KMeans(n_clusters=k, n_init=10, random_state=0).fit(_x(d))


def _grupos(d: Dados, k: int) -> pd.Series:
    return pd.Series(_kmeans(d, k).labels_, index=d.tabelas["times"].index)


def _atual(d: Dados) -> int:
    """Linha da fase mais recente do próximo adversário."""
    t = d.tabelas["times"]
    return t[t["quem"] == "adversário"]["fase"].idxmax()


def _silhueta(d: Dados, k: int) -> float:
    return float(silhouette_score(_x(d), _kmeans(d, k).labels_))


# ------------------------------------------------------------ t1: agrupar
def grupo_do_adversario(d: Dados, rng) -> Gabarito:
    g = _grupos(d, 4)
    return Gabarito(int((g == g[_atual(d)]).sum()))


def maior_grupo(d: Dados, rng) -> Gabarito:
    return Gabarito(int(_grupos(d, 3).value_counts().max()))


def inercia(d: Dados, rng) -> Gabarito:
    return Gabarito(round(float(_kmeans(d, 4).inertia_), 4))


def suas_fases_no_grupo_do_adversario(d: Dados, rng) -> Gabarito:
    g = _grupos(d, 4)
    t = d.tabelas["times"]
    return Gabarito(int(((g == g[_atual(d)]) & (t["quem"] == "seu clube")).sum()))


# ------------------------------------------------------------ t2: quantos grupos
def melhor_k_silhueta(d: Dados, rng) -> Gabarito:
    if len(d.tabelas["times"]) < 10:
        raise Indefinida
    notas = {k: _silhueta(d, k) for k in range(2, 7)}
    ordem = sorted(notas.values(), reverse=True)
    if ordem[0] - ordem[1] < 0.01:
        raise Indefinida
    return Gabarito(max(notas, key=notas.get))


def silhueta_k3(d: Dados, rng) -> Gabarito:
    return Gabarito(round(_silhueta(d, 3), 5))


def cotovelo(d: Dados, rng) -> Gabarito:
    return Gabarito(round(float(_kmeans(d, 2).inertia_ - _kmeans(d, 3).inertia_), 4))


def silhueta_k4_menos_k2(d: Dados, rng) -> Gabarito:
    return Gabarito(round(_silhueta(d, 4) - _silhueta(d, 2), 5))


# ------------------------------------------------------------ t3: perfil dos grupos
def _do_grupo_do_adversario(d: Dados) -> pd.DataFrame:
    g = _grupos(d, 4)
    return d.tabelas["times"][g == g[_atual(d)]]


def atributo_do_grupo_do_adversario(d: Dados, rng) -> Gabarito:
    m = _kmeans(d, 4)
    centro = pd.Series(m.cluster_centers_[m.labels_[_atual(d)]], index=ATRIBUTOS)
    ordem = centro.sort_values(ascending=False)
    if ordem.iloc[0] - ordem.iloc[1] < 0.05:
        raise Indefinida
    return Gabarito(aceitos=mais_altos(centro))


def posse_do_grupo_do_adversario(d: Dados, rng) -> Gabarito:
    return Gabarito(round(float(_do_grupo_do_adversario(d)["posse"].mean()), 4))


def faltas_no_grupo_de_mais_posse(d: Dados, rng) -> Gabarito:
    t = d.tabelas["times"].assign(grupo=_grupos(d, 4).to_numpy())
    medias = t.groupby("grupo")[["posse", "faltas"]].mean()
    if medias["posse"].sort_values().diff().iloc[-1] < 0.05:
        raise Indefinida
    return Gabarito(round(float(medias.loc[medias["posse"].idxmax(), "faltas"]), 4))


def times_no_grupo_de_menos_posse(d: Dados, rng) -> Gabarito:
    t = d.tabelas["times"].assign(grupo=_grupos(d, 4).to_numpy())
    medias = t.groupby("grupo")["posse"].mean()
    if medias.sort_values().diff().iloc[1] < 0.05:
        raise Indefinida
    return Gabarito(int((t["grupo"] == medias.idxmin()).sum()))


# ------------------------------------------------------------ decisão
def decisao(d: Dados) -> list[Campo]:
    """A melhor formação é a que neutraliza o estilo real (oculto) do adversário."""
    melhor = CONTRA[d.oculto["estilo"]]
    valores = {f: 1.0 if f == melhor else 0.2 for f in FORMACOES}
    return [Campo("formacao", list(FORMACOES.items()), valores, neutro=0.4)]
