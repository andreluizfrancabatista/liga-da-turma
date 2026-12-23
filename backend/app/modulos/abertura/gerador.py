"""Missão 1: o primeiro contato com o mercado. Tarefas simples sobre a base e o primeiro relatório de scouting."""

import numpy as np
import pandas as pd

from app.modulos.base import Contexto, Dados, Gabarito, Indefinida, mais_altos

NOMES_POSICAO = {"GOL": "goleiro", "ZAG": "zagueiro", "LAT": "lateral", "VOL": "volante", "MEI": "meia",
                 "ATA": "atacante"}  # fmt: skip


def gerar(ctx: Contexto) -> Dados:
    return Dados({"mercado": ctx.mercado.copy()})


def decisao(dados: Dados) -> list:
    return []


def _posicao(rng) -> str:
    return str(rng.choice(list(NOMES_POSICAO)))


def _reais(valor: int) -> str:
    return f"{valor:,}".replace(",", ".")


def quantos_por_posicao(d: Dados, rng) -> Gabarito:
    df, p = d.tabelas["mercado"], _posicao(rng)
    return Gabarito(int((df["posicao"] == p).sum()), textos={"posicao": f"{NOMES_POSICAO[p]} ({p})"},
                    erros_comuns=[(len(df), "Esse é o total da base. Filtre a posição pedida.")])  # fmt: skip


def jovens_baratos(d: Dados, rng) -> Gabarito:
    df = d.tabelas["mercado"]
    idade, valor = int(rng.choice([20, 21, 22])), int(rng.choice([150_000, 200_000, 300_000]))
    certo = int(((df["idade"] <= idade) & (df["valor"] <= valor)).sum())
    errado = int(((df["idade"] < idade) & (df["valor"] < valor)).sum())
    comuns = [(errado, "Você usou menor que. O enunciado diz até: inclua o limite.")] if errado != certo else []
    return Gabarito(certo, textos={"idade": idade, "valor": _reais(valor)}, erros_comuns=comuns)


def idade_media(d: Dados, rng) -> Gabarito:
    df, p = d.tabelas["mercado"], _posicao(rng)
    media = round(float(df.loc[df["posicao"] == p, "idade"].mean()), 1)
    geral = round(float(df["idade"].mean()), 1)
    comuns = [(geral, "Essa é a média da base toda. Filtre a posição antes.")] if geral != media else []
    return Gabarito(media, textos={"posicao": f"{NOMES_POSICAO[p]} ({p})"}, erros_comuns=comuns)


def posicao_mais_cara(d: Dados, rng) -> Gabarito:
    df = d.tabelas["mercado"]
    medias = df.groupby("posicao")["valor"].mean()
    soma = df.groupby("posicao")["valor"].sum().idxmax()
    certos = mais_altos(medias.round(0))
    comuns = [(soma, "Essa posição tem o maior valor somado, porque tem mais jogadores. Use a média.")]
    return Gabarito(certos[0], aceitos=certos, erros_comuns=[c for c in comuns if c[0] not in certos])


def artilheiro_barato(d: Dados, rng) -> Gabarito:
    df = d.tabelas["mercado"]
    valor = int(rng.choice([300_000, 500_000, 800_000]))
    filtro = df[df["valor"] <= valor]
    if filtro.empty:
        raise Indefinida
    nomes = filtro.loc[filtro["gols"] == filtro["gols"].max(), "nome"].tolist()
    geral = df.loc[df["gols"].idxmax(), "nome"]
    comuns = [(geral, "Esse é o artilheiro da base toda. Ele vale mais que o limite.")] if geral not in nomes else []
    return Gabarito(nomes[0], aceitos=nomes, textos={"valor": _reais(valor)}, erros_comuns=comuns)


def mais_caro_jovem(d: Dados, rng) -> Gabarito:
    df = d.tabelas["mercado"]
    idade = int(rng.choice([19, 20, 21]))
    filtro = df[df["idade"] <= idade]
    if filtro.empty:
        raise Indefinida
    nomes = filtro.loc[filtro["valor"] == filtro["valor"].max(), "nome"].tolist()
    return Gabarito(nomes[0], aceitos=nomes, textos={"idade": idade})


def primeiro_scouting(d: Dados, rng) -> Gabarito:
    """Sem resposta: a tarefa se completa quando o primeiro relatório de scouting chega."""
    return Gabarito(None)


def tabela_mercado(base) -> pd.DataFrame:
    """A tabela da missão: o cadastro público e os gols da última temporada (sem o erro do olheiro)."""
    return pd.DataFrame(
        {
            "id": [a.jogador.id for a in base],
            "nome": [a.jogador.nome for a in base],
            "posicao": [a.jogador.posicao for a in base],
            "idade": [a.jogador.idade for a in base],
            "reputacao": [round(a.reputacao, 1) for a in base],
            "valor": [a.valor for a in base],
            "gols": np.array([a.historico[-1]["gols"] for a in base]),
        }
    )
