"""Atuações e partidas do clube, para estudar correlação."""

import itertools

import pandas as pd

from app.modulos.base import Campo, Contexto, Dados, Gabarito, Indefinida, atuacoes, jogos, mais_altos

NUMEROS = ["minutos", "gols", "finalizacoes", "passes", "desarmes", "distancia_km", "sprints", "nota"]
CANDIDATAS = ["finalizacoes", "passes", "desarmes", "distancia_km", "sprints"]
DO_JOGO = ["posse", "finalizacoes", "no_alvo", "escanteios", "passes", "faltas"]
POSICOES = {"ZAG": "zagueiro", "LAT": "lateral", "VOL": "volante", "MEI": "meia", "ATA": "atacante"}
TREINOS = {
    "finalizacoes": "Finalização",
    "passes": "Passe",
    "desarmes": "Marcação",
    "distancia_km": "Resistência",
    "sprints": "Velocidade",
}


def gerar(ctx: Contexto) -> Dados:
    tabela = atuacoes(ctx.partidas, ctx.clube_id, ctx.nomes)
    return Dados({"atuacoes": tabela, "partidas": jogos(ctx.partidas, ctx.clube_id)})


def _sem_empate(serie: pd.Series, quantos: int = 1, folga: float = 0.01) -> None:
    ordem = serie.sort_values(ascending=False).to_numpy()
    if any(ordem[i] - ordem[i + 1] < folga for i in range(min(quantos, len(ordem) - 1))):
        raise Indefinida


def _linha(d: Dados) -> pd.DataFrame:
    a = d.tabelas["atuacoes"]
    return a[a["posicao"] != "GOL"]


# ------------------------------------------------------------ t1: correlação com a nota
def correlacao_com_nota(d: Dados, rng) -> Gabarito:
    x = str(rng.choice(CANDIDATAS))
    a = d.tabelas["atuacoes"]
    return Gabarito(
        round(float(a[x].corr(a["nota"])), 4),
        textos={"metrica": x},
        erros_comuns=[
            (
                round(float(a[x].corr(a["nota"], method="spearman")), 4),
                "Esse é o coeficiente de Spearman. Use o de Pearson, o padrão do corr().",
            ),
        ],
    )


def metrica_mais_ligada_a_nota(d: Dados, rng) -> Gabarito:
    a = d.tabelas["atuacoes"]
    r = a[CANDIDATAS].corrwith(a["nota"])
    _sem_empate(r)
    menor = [m for m in mais_altos(-r) if m not in mais_altos(r)]
    return Gabarito(
        aceitos=mais_altos(r),
        erros_comuns=[
            (m, "Essa é a métrica com a correlação mais negativa. A pergunta quer a mais positiva.") for m in menor
        ],
    )


def spearman_com_nota(d: Dados, rng) -> Gabarito:
    x = str(rng.choice(CANDIDATAS))
    a = d.tabelas["atuacoes"]
    return Gabarito(
        round(float(a[x].corr(a["nota"], method="spearman")), 4),
        textos={"metrica": x},
        erros_comuns=[
            (round(float(a[x].corr(a["nota"])), 4), "Esse é o coeficiente de Pearson. Use method='spearman'.")
        ],
    )


def pares_fortes(d: Dados, rng) -> Gabarito:
    m = d.tabelas["atuacoes"][NUMEROS].corr()
    valores = [abs(m.loc[x, y]) for x, y in itertools.combinations(NUMEROS, 2)]
    if any(abs(v - 0.5) < 0.01 for v in valores):
        raise Indefinida
    certos = sum(v > 0.5 for v in valores)
    return Gabarito(
        certos,
        erros_comuns=[
            (2 * certos + len(NUMEROS), "Você contou a diagonal e cada par duas vezes. A matriz é simétrica."),
            (2 * certos, "Você contou cada par duas vezes. A matriz é simétrica."),
            (certos + len(NUMEROS), "Você contou a diagonal, em que cada métrica se compara com ela mesma."),
        ],
    )


# ------------------------------------------------------------ t2: números das partidas
def estatistica_ligada_aos_gols(d: Dados, rng) -> Gabarito:
    p = d.tabelas["partidas"]
    r = p[DO_JOGO].corrwith(p["gols_pro"])
    _sem_empate(r)
    return Gabarito(aceitos=mais_altos(r))


def correlacao_posse_pontos(d: Dados, rng) -> Gabarito:
    p = d.tabelas["partidas"]
    return Gabarito(round(float(p["posse"].corr(p["pontos"])), 4))


def tres_ligadas_aos_pontos(d: Dados, rng) -> Gabarito:
    p = d.tabelas["partidas"]
    r = p[[*DO_JOGO, "gols_pro"]].corrwith(p["pontos"])
    _sem_empate(r, quantos=3)
    absolutos = r.abs().sort_values(ascending=False)
    return Gabarito(
        list(r.sort_values(ascending=False).index[:3]),
        erros_comuns=[
            (
                list(absolutos.index[:3]),
                "Parece que você ordenou pelo valor absoluto. A pergunta quer as mais positivas.",
            )
        ],
    )


def correlacao_com_gols_sofridos(d: Dados, rng) -> Gabarito:
    x = str(rng.choice(["posse", "faltas", "passes", "escanteios"]))
    p = d.tabelas["partidas"]
    return Gabarito(round(float(p[x].corr(p["gols_contra"])), 4), textos={"metrica": x})


# ------------------------------------------------------------ t3: correlação por grupo
def correlacao_na_posicao(d: Dados, rng) -> Gabarito:
    x, y = [("passes", "nota"), ("desarmes", "nota"), ("sprints", "distancia_km"), ("finalizacoes", "nota")][
        int(rng.integers(4))
    ]
    posicao = str(rng.choice(list(POSICOES)))
    a = d.tabelas["atuacoes"]
    grupo = a[a["posicao"] == posicao]
    if len(grupo) < 20:
        raise Indefinida
    return Gabarito(
        round(float(grupo[x].corr(grupo[y])), 4),
        textos={"x": x, "y": y, "posicao": POSICOES[posicao], "sigla": posicao},
        erros_comuns=[
            (round(float(a[x].corr(a[y])), 4), "Essa é a correlação com todas as posições. Filtre a posição pedida.")
        ],
    )


def posicao_com_maior_correlacao(d: Dados, rng) -> Gabarito:
    x = str(rng.choice(["passes", "desarmes", "finalizacoes"]))
    a = _linha(d)
    r = a.groupby("posicao")[[x, "nota"]].corr().xs(x, level=1)["nota"]
    _sem_empate(r)
    return Gabarito(aceitos=mais_altos(r), textos={"metrica": x})


def distancia_em_jogo_inteiro(d: Dados, rng) -> Gabarito:
    a = d.tabelas["atuacoes"]
    inteiro = a[a["minutos"] >= 85]
    return Gabarito(
        round(float(inteiro["distancia_km"].corr(inteiro["nota"])), 4),
        erros_comuns=[
            (
                round(float(a["distancia_km"].corr(a["nota"])), 4),
                "Essa é a correlação com todas as atuações. Considere só quem jogou 85 minutos ou mais.",
            )
        ],
    )


def distancia_por_minuto(d: Dados, rng) -> Gabarito:
    a = d.tabelas["atuacoes"]
    a = a[a["minutos"] >= 30]
    ritmo = a["distancia_km"] / a["minutos"]
    return Gabarito(
        round(float(ritmo.corr(a["nota"])), 4),
        erros_comuns=[
            (
                round(float(a["distancia_km"].corr(a["nota"])), 4),
                "Essa é a correlação da distância total. Divida pelos minutos antes.",
            )
        ],
    )


# ------------------------------------------------------------ decisão
def decisao(d: Dados) -> list[Campo]:
    a = _linha(d)
    r = a[list(TREINOS)].corrwith(a["nota"])
    valores = {m: float(r[m]) for m in TREINOS}
    neutro = 2 * sum(valores.values()) / len(valores)
    return [Campo("foco", list(TREINOS.items()), valores, neutro=neutro, maximo=2)]
