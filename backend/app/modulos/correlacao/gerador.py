"""Missão 5: correlações. O que acompanha a reputação, e se a reputação exagera os gols."""

import pandas as pd

from app.modulos import mercado
from app.modulos.base import Contexto, Dados, Gabarito, Indefinida

COLUNAS = ["id", "nome", "posicao", "idade", "reputacao", "valor", "jogos", "minutos", "gols", "assistencias",
           "passes", "desarmes"]  # fmt: skip
FOLGA = 0.02  # diferença mínima entre a primeira e a segunda colocada, para a resposta não depender de arredondamento


def gerar(ctx: Contexto) -> Dados:
    cadastro, temporadas, _ = mercado.amostra(ctx)
    t = cadastro.merge(temporadas[temporadas["temporada"] == 3], on="id")[COLUNAS]
    return Dados({"observados": t.reset_index(drop=True)})


def decisao(dados: Dados) -> list:
    return []


def _o(d: Dados) -> pd.DataFrame:
    return d.tabelas["observados"]


def _r(x: float) -> float:
    return round(float(x), 2)


def _primeira(serie: pd.Series, maior: bool = True) -> str:
    s = serie.sort_values(ascending=not maior)
    if abs(s.iloc[0] - s.iloc[1]) < FOLGA:
        raise Indefinida
    return str(s.index[0])


def corr_par(d: Dados, rng) -> Gabarito:
    a, b = [("minutos", "gols"), ("jogos", "minutos"), ("valor", "reputacao"), ("passes", "assistencias")][
        int(rng.integers(4))
    ]
    return Gabarito(_r(_o(d)[a].corr(_o(d)[b])), textos={"a": a, "b": b})


def corr_par_posicao(d: Dados, rng) -> Gabarito:
    p, (a, b) = [("ATA", ("minutos", "gols")), ("ZAG", ("minutos", "desarmes")), ("MEI", ("passes", "assistencias"))][
        int(rng.integers(3))
    ]
    o = _o(d)[_o(d)["posicao"] == p]
    return Gabarito(_r(o[a].corr(o[b])), textos={"posicao": f"{mercado.NOMES_POSICAO[p]}s ({p})", "a": a, "b": b})


def corr_idade(d: Dados, rng) -> Gabarito:
    return Gabarito(_r(_o(d)["idade"].corr(_o(d)["reputacao"])))


def corr_minimo_minutos(d: Dados, rng) -> Gabarito:
    minutos = int(rng.choice([500, 900, 1200]))
    o = _o(d)[_o(d)["minutos"] >= minutos]
    todos = _r(_o(d)["minutos"].corr(_o(d)["gols"]))
    certo = _r(o["minutos"].corr(o["gols"]))
    comuns = [(todos, "Essa é a correlação de todos. Filtre quem jogou o mínimo pedido.")]
    return Gabarito(certo, textos={"minutos": minutos}, erros_comuns=[c for c in comuns if abs(c[0] - certo) > 0.011])


def segue_reputacao(d: Dados, rng) -> Gabarito:
    o = _o(d)
    return Gabarito(_primeira(o[["minutos", "gols", "assistencias", "passes", "desarmes"]].corrwith(o["reputacao"])))


def segue_reputacao_posicao(d: Dados, rng) -> Gabarito:
    p = str(rng.choice(["ZAG", "LAT", "VOL", "MEI", "ATA"]))
    o = _o(d)[_o(d)["posicao"] == p]
    certo = _primeira(o[["gols", "assistencias", "passes", "desarmes"]].corrwith(o["reputacao"]))
    return Gabarito(certo, textos={"posicao": f"{mercado.NOMES_POSICAO[p]}s ({p})"})


def segue_valor(d: Dados, rng) -> Gabarito:
    o = _o(d)
    return Gabarito(
        _primeira(o[["idade", "jogos", "minutos", "gols", "assistencias", "desarmes"]].corrwith(o["valor"]))
    )


def menos_ligada(d: Dados, rng) -> Gabarito:
    o = _o(d)
    c = o[["idade", "jogos", "minutos", "gols", "assistencias", "passes", "desarmes"]].corrwith(o["reputacao"])
    certo = _primeira(c.abs(), maior=False)
    sem_abs = str(c.idxmin())
    comuns = [(sem_abs, "Essa é a mais negativa. Perto de zero vale para os dois lados.")]
    return Gabarito(certo, erros_comuns=[x for x in comuns if x[0] != certo])


def exagero_gols(d: Dados, rng) -> Gabarito:
    a = _o(d)[_o(d)["posicao"] == "ATA"]
    return Gabarito(_r(a["reputacao"].corr(a["gols"]) - a["reputacao"].corr(a["minutos"])))


def gols_por_jogo(d: Dados, rng) -> Gabarito:
    p = str(rng.choice(["MEI", "ATA"]))
    o = _o(d)[(_o(d)["posicao"] == p) & (_o(d)["jogos"] >= 5)]
    return Gabarito(
        _r((o["gols"] / o["jogos"]).corr(o["reputacao"])), textos={"posicao": f"{mercado.NOMES_POSICAO[p]}s ({p})"}
    )


def spearman_valor(d: Dados, rng) -> Gabarito:
    o = _o(d)
    certo = _r(o["valor"].corr(o["gols"], method="spearman"))
    comuns = [(_r(o["valor"].corr(o["gols"])), "Essa é a correlação comum (Pearson). A pergunta pede a de Spearman.")]
    return Gabarito(certo, erros_comuns=[c for c in comuns if abs(c[0] - certo) > 0.011])


def diferenca_spearman(d: Dados, rng) -> Gabarito:
    b = str(rng.choice(["reputacao", "minutos", "gols"]))
    o = _o(d)
    return Gabarito(_r(o["valor"].corr(o[b], method="spearman") - o["valor"].corr(o[b])), textos={"b": b})
