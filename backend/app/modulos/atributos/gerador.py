"""Missão 6: indicadores criados pelo aluno. Por 90 minutos, preço por gol e o mínimo de minutos."""

import pandas as pd

from app.modulos import mercado
from app.modulos.base import Contexto, Dados, Gabarito, Indefinida

TEMPORADAS = ["id", "temporada", "jogos", "minutos", "gols", "assistencias", "passes", "passes_certos", "desarmes"]


def gerar(ctx: Contexto) -> Dados:
    cadastro, temporadas, _ = mercado.amostra(ctx)
    cadastro = cadastro[["id", "nome", "posicao", "idade", "reputacao", "valor"]]
    estreantes = set(cadastro["id"].sample(max(5, len(cadastro) // 30), random_state=int(ctx.rng.integers(2**31))))
    temporadas = temporadas[~temporadas["id"].isin(estreantes)][TEMPORADAS]
    return Dados({"cadastro": cadastro.reset_index(drop=True), "temporadas": temporadas.reset_index(drop=True)})


def decisao(dados: Dados) -> list:
    return []


def _t(d: Dados, so_ultima: bool = False) -> pd.DataFrame:
    temps = d.tabelas["temporadas"]
    if so_ultima:
        temps = temps[temps["temporada"] == 3]
    somas = temps.drop(columns="temporada").groupby("id", as_index=False).sum()
    t = d.tabelas["cadastro"].merge(somas, on="id", how="left").fillna(0)
    jogou = t["minutos"] > 0
    for c in ("gols", "assistencias", "desarmes"):
        t[f"{c}_90"] = (t[c] / t["minutos"].where(jogou) * 90).fillna(0)
    t["taxa_passe"] = t["passes_certos"] / t["passes"].where(t["passes"] > 0)
    return t


def _nome(serie: pd.Series, maior: bool = True) -> Gabarito:
    if serie.dropna().empty:
        raise Indefinida
    certos = mercado.empates(serie.dropna().round(6), maior)
    return Gabarito(certos[0], aceitos=certos)


def _pos(p: str) -> str:
    return f"{mercado.NOMES_POSICAO[p]}s ({p})"


def _minutos(rng) -> int:
    return int(rng.choice([900, 1500, 2000]))


def lider_gols_90(d: Dados, rng) -> Gabarito:
    m, t = _minutos(rng), _t(d)
    g = _nome(t[t["minutos"] >= m].set_index("nome")["gols_90"])
    sem = str(t[t["minutos"] > 0].set_index("nome")["gols_90"].idxmax())
    g.erros_comuns = (
        [(sem, "Esse jogador jogou poucos minutos. Aplique o mínimo pedido.")] if sem not in g.aceitos else []
    )
    g.textos = {"minutos": m}
    return g


def lider_desarmes_90(d: Dados, rng) -> Gabarito:
    m, p, t = _minutos(rng), str(rng.choice(["ZAG", "VOL", "LAT"])), _t(d)
    g = _nome(t[(t["minutos"] >= m) & (t["posicao"] == p)].set_index("nome")["desarmes_90"])
    g.textos = {"minutos": m, "posicao": _pos(p)}
    return g


def lider_assistencias_90(d: Dados, rng) -> Gabarito:
    m, t = _minutos(rng), _t(d)
    g = _nome(t[(t["minutos"] >= m) & (t["posicao"] == "MEI")].set_index("nome")["assistencias_90"])
    g.textos = {"minutos": m}
    return g


def media_gols_90(d: Dados, rng) -> Gabarito:
    m, p, t = _minutos(rng), str(rng.choice(["MEI", "ATA"])), _t(d)
    certo = round(float(t[(t["minutos"] >= m) & (t["posicao"] == p)]["gols_90"].mean()), 2)
    return Gabarito(certo, textos={"minutos": m, "posicao": _pos(p)})


def preco_por_gol(d: Dados, rng) -> Gabarito:
    gols, t = int(rng.choice([5, 10, 15])), _t(d)
    f = t[(t["posicao"] == "ATA") & (t["gols"] >= gols)].set_index("nome")
    g = _nome(f["valor"] / f["gols"], maior=False)
    g.textos = {"gols": gols}
    return g


def preco_por_gol_medio(d: Dados, rng) -> Gabarito:
    gols, p, t = int(rng.choice([3, 5])), str(rng.choice(["MEI", "ATA"])), _t(d)
    f = t[(t["posicao"] == p) & (t["gols"] >= gols)]
    if f.empty:
        raise Indefinida
    certo = round(float((f["valor"] / f["gols"]).median()))
    media = round(float((f["valor"] / f["gols"]).mean()))
    return Gabarito(certo, textos={"gols": gols, "posicao": _pos(p)},
                    erros_comuns=[(media, "Essa é a média. A pergunta pede a mediana.")])  # fmt: skip


def preco_por_participacao(d: Dados, rng) -> Gabarito:
    minimo, t = int(rng.choice([5, 8, 10])), _t(d)
    t["participacoes"] = t["gols"] + t["assistencias"]
    f = t[(t["posicao"] == "MEI") & (t["participacoes"] >= minimo)].set_index("nome")
    g = _nome(f["valor"] / f["participacoes"], maior=False)
    g.textos = {"minimo": minimo}
    return g


def preco_por_gol_ultima(d: Dados, rng) -> Gabarito:
    gols, t = int(rng.choice([3, 5, 8])), _t(d, so_ultima=True)
    f = t[t["gols"] >= gols].set_index("nome")
    g = _nome(f["valor"] / f["gols"], maior=False)
    g.textos = {"gols": gols}
    return g


def quantos_passam(d: Dados, rng) -> Gabarito:
    m, t = _minutos(rng), _t(d)
    return Gabarito(int((t["minutos"] >= m).sum()), textos={"minutos": m})


def lider_sem_filtro(d: Dados, rng) -> Gabarito:
    t = _t(d)
    t = t[t["minutos"] > 0]
    topo = t[t["gols_90"].round(6) == t["gols_90"].round(6).max()]
    if len(topo) > 1:
        raise Indefinida
    return Gabarito(int(topo["minutos"].iloc[0]))


def taxa_de_passe(d: Dados, rng) -> Gabarito:
    m, p, t = _minutos(rng), str(rng.choice(["ZAG", "VOL", "MEI"])), _t(d)
    g = _nome(t[(t["minutos"] >= m) & (t["posicao"] == p)].set_index("nome")["taxa_passe"])
    g.textos = {"minutos": m, "posicao": _pos(p)}
    return g


def mediana_desarmes(d: Dados, rng) -> Gabarito:
    m, p, t = _minutos(rng), str(rng.choice(["ZAG", "VOL", "LAT"])), _t(d)
    f = t[t["posicao"] == p]
    certo = round(float(f[f["minutos"] >= m]["desarmes_90"].median() - f[f["minutos"] > 0]["desarmes_90"].median()), 2)
    return Gabarito(certo, textos={"minutos": m, "posicao": _pos(p)})
