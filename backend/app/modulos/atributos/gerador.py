"""Atuações e cadastro do clube, para criar atributos."""

import numpy as np
import pandas as pd

from app.modulos.base import Campo, Contexto, Dados, Gabarito, Indefinida, atuacoes, mais_altos

MINIMO_MINUTOS = 900
POSICOES = ("ATA", "GOL", "LAT", "MEI", "VOL", "ZAG")


def gerar(ctx: Contexto) -> Dados:
    cadastro = pd.DataFrame(
        [
            {"jogador_id": j.id, "nome": j.nome, "posicao": j.posicao, "idade": j.idade, "altura_cm": j.altura_cm,
             "peso_kg": j.peso_kg, "pe": j.pe}
            for j in ctx.jogadores
        ]
    )  # fmt: skip
    return Dados({"atuacoes": atuacoes(ctx.partidas, ctx.clube_id, ctx.nomes), "jogadores": cadastro})


def _ordem(d: Dados) -> pd.DataFrame:
    return d.tabelas["atuacoes"].sort_values(["temporada", "jornada"], kind="stable")


def _por_90(d: Dados, coluna: str) -> pd.Series:
    soma = d.tabelas["atuacoes"].groupby("nome")[["minutos", coluna]].sum()
    soma = soma[soma["minutos"] >= MINIMO_MINUTOS]
    return soma[coluna] / soma["minutos"] * 90


def _sem_empate(serie: pd.Series, quantos: int = 1, folga: float = 0.005) -> None:
    ordem = serie.sort_values(ascending=False).to_numpy()
    if len(ordem) <= quantos or any(ordem[i] - ordem[i + 1] < folga for i in range(quantos)):
        raise Indefinida


# ------------------------------------------------------------ t1: taxas por 90 minutos
def artilheiro_por_90(d: Dados, rng) -> Gabarito:
    taxa = _por_90(d, "gols")
    _sem_empate(taxa)
    total = d.tabelas["atuacoes"].groupby("nome")["gols"].sum()
    certos = mais_altos(taxa)
    return Gabarito(
        aceitos=certos,
        textos={"minimo": MINIMO_MINUTOS},
        erros_comuns=[
            (n, "Esse é quem fez mais gols no total. A pergunta é por 90 minutos.")
            for n in mais_altos(total)
            if n not in certos
        ],
    )


def gols_por_90_de(d: Dados, rng) -> Gabarito:
    taxa = _por_90(d, "gols")
    candidatos = sorted(taxa[taxa > 0].index)
    if not candidatos:
        raise Indefinida
    nome = str(rng.choice(candidatos))
    a = d.tabelas["atuacoes"]
    media = float(a.loc[a["nome"] == nome, "gols"].mean())
    return Gabarito(
        round(float(taxa[nome]), 4),
        textos={"nome": nome},
        erros_comuns=[
            (round(media, 4), "Essa é a média de gols por atuação. Some os gols e os minutos e converta para 90.")
        ],
    )


def finalizadores(d: Dados, rng) -> Gabarito:
    taxa = _por_90(d, "finalizacoes")
    limite = 1.5
    if (abs(taxa - limite) < 0.005).any():
        raise Indefinida
    return Gabarito(int((taxa > limite).sum()), textos={"minimo": MINIMO_MINUTOS})


def tres_desarmadores(d: Dados, rng) -> Gabarito:
    taxa = _por_90(d, "desarmes")
    _sem_empate(taxa, quantos=3)
    total = d.tabelas["atuacoes"].groupby("nome")["desarmes"].sum().sort_values(ascending=False)
    return Gabarito(
        list(taxa.sort_values(ascending=False).index[:3]),
        textos={"minimo": MINIMO_MINUTOS},
        erros_comuns=[
            (list(total.index[:3]), "Esses são os que mais desarmaram no total. A pergunta é por 90 minutos.")
        ],
    )


# ------------------------------------------------------------ t2: forma recente
def _com_atuacoes(d: Dados, minimo: int) -> list[str]:
    contagem = d.tabelas["atuacoes"].groupby("nome").size()
    return sorted(contagem[contagem >= minimo].index)


def _forma(d: Dados, janela: int) -> pd.Series:
    """Última média móvel de cada jogador."""
    return _ordem(d).groupby("nome")["nota"].apply(lambda s: s.rolling(janela).mean().iloc[-1]).dropna()


def forma_de(d: Dados, rng) -> Gabarito:
    nome = str(rng.choice(_com_atuacoes(d, 8)))
    a = d.tabelas["atuacoes"]
    return Gabarito(
        round(float(_forma(d, 5)[nome]), 4),
        textos={"nome": nome},
        erros_comuns=[
            (
                round(float(a.loc[a["nome"] == nome, "nota"].mean()), 4),
                "Essa é a média de todas as atuações. Use só as 5 últimas.",
            ),
            (
                round(float(a.loc[a["nome"] == nome, "nota"].head(5).mean()), 4),
                "Essas são as 5 primeiras atuações. Ordene e use as últimas.",
            ),
        ],
    )


def mais_em_forma(d: Dados, rng) -> Gabarito:
    forma = _forma(d, 5)[_com_atuacoes(d, 10)]
    _sem_empate(forma)
    return Gabarito(aceitos=mais_altos(forma))


def forma_do_time(d: Dados, rng) -> Gabarito:
    por_jogo = _ordem(d).groupby(["temporada", "jornada"])["nota"].mean()
    return Gabarito(
        round(float(por_jogo.rolling(5).mean().iloc[-1]), 4),
        erros_comuns=[
            (round(float(por_jogo.mean()), 4), "Essa é a média de todas as partidas. Use a média móvel das 5 últimas.")
        ],
    )


def jogos_acima_de(d: Dados, rng) -> Gabarito:
    nome = str(rng.choice(_com_atuacoes(d, 10)))
    a = _ordem(d)
    movel = a.loc[a["nome"] == nome, "nota"].rolling(3).mean().dropna()
    if (abs(movel - 7) < 1e-6).any():
        raise Indefinida
    return Gabarito(int((movel > 7).sum()), textos={"nome": nome})


# ------------------------------------------------------------ t3: transformar colunas
def _tabela(df: pd.DataFrame) -> Gabarito:
    return Gabarito(df.reset_index(drop=True))


def one_hot(d: Dados, rng) -> Gabarito:
    j = d.tabelas["jogadores"]
    colunas = {f"pos_{p}": (j["posicao"] == p).astype(int) for p in POSICOES}
    return _tabela(pd.DataFrame({"jogador_id": j["jogador_id"], **colunas}))


def min_max(d: Dados, rng) -> Gabarito:
    j = d.tabelas["jogadores"]
    a = j["altura_cm"]
    return _tabela(pd.DataFrame({"jogador_id": j["jogador_id"], "altura_norm": (a - a.min()) / (a.max() - a.min())}))


def z_score(d: Dados, rng) -> Gabarito:
    j = d.tabelas["jogadores"]
    p = j["peso_kg"]
    return _tabela(pd.DataFrame({"jogador_id": j["jogador_id"], "peso_z": (p - p.mean()) / p.std()}))


def faixas_de_idade(d: Dados, rng) -> Gabarito:
    j = d.tabelas["jogadores"]
    faixa = pd.cut(j["idade"], [0, 23, 29, 99], labels=["jovem", "auge", "veterano"]).astype(str)
    return _tabela(pd.DataFrame({"jogador_id": j["jogador_id"], "faixa": faixa}))


# ------------------------------------------------------------ decisão
def decisao(d: Dados) -> list[Campo]:
    a = _ordem(d)
    linha = d.tabelas["jogadores"]
    linha = linha[linha["posicao"] != "GOL"]
    ultimas = a.groupby("nome")["nota"].apply(lambda s: s.tail(5).mean())
    media = float(a["nota"].mean())
    valores = {
        str(i): float(ultimas.get(n, media - 0.3)) for i, n in zip(linha["jogador_id"], linha["nome"], strict=True)
    }
    opcoes = [
        (str(i), f"{n} ({p})")
        for i, n, p in sorted(
            zip(linha["jogador_id"], linha["nome"], linha["posicao"], strict=True), key=lambda x: x[1]
        )
    ]
    neutro = 4 * float(np.mean(list(valores.values())))
    return [Campo("titulares", opcoes, valores, neutro=neutro, maximo=4)]
