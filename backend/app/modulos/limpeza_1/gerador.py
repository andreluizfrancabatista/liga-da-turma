"""Missão 2: a planilha suja do olheiro. Linhas repetidas, ausentes e textos escritos de várias formas."""

import numpy as np
import pandas as pd

from app.modulos import mercado
from app.modulos.base import Contexto, Dados, Gabarito

COLUNAS = ["id", "nome", "posicao", "idade", "altura_cm", "peso_kg", "pe", "valor"]


def _formas(p: str) -> list[str]:
    nome = mercado.NOMES_POSICAO[p]
    return [nome, nome.capitalize(), p, f" {nome.capitalize()}", nome.upper()]


def gerar(ctx: Contexto) -> Dados:
    rng = ctx.rng
    cadastro, _, _ = mercado.amostra(ctx)
    limpo = cadastro.sample(int(rng.integers(120, 161)), random_state=int(rng.integers(2**31)))[COLUNAS].copy()
    limpo["altura_cm"] = limpo["altura_cm"].astype(float)
    limpo["peso_kg"] = limpo["peso_kg"].astype(float)
    suja = limpo.copy()
    suja["posicao"] = [str(rng.choice(_formas(p))) for p in suja["posicao"]]
    suja["pe"] = [str(rng.choice([v, v.capitalize(), f"{v} ", v.upper()])) for v in suja["pe"]]
    for coluna, taxa in (("altura_cm", 0.09), ("peso_kg", 0.06), ("pe", 0.04)):
        suja.loc[rng.random(len(suja)) < taxa, coluna] = np.nan
    # Cópias idênticas e cópias com o texto mudado (o mesmo id)
    identicas = suja.sample(max(4, len(suja) // 16), random_state=int(rng.integers(2**31)))
    disfarcadas = suja.sample(max(3, len(suja) // 25), random_state=int(rng.integers(2**31))).copy()
    disfarcadas["nome"] = [f"{n} " if rng.random() < 0.5 else n.upper() for n in disfarcadas["nome"]]
    tabela = pd.concat([suja, identicas, disfarcadas]).sample(frac=1, random_state=int(rng.integers(2**31)))
    return Dados({"planilha": tabela.reset_index(drop=True)}, {"limpo": limpo})


def decisao(dados: Dados) -> list:
    return []


def _limpa(d: Dados) -> pd.DataFrame:
    """Uma linha por id, posição e pé padronizados: o que as tarefas da t3 pedem."""
    t = d.tabelas["planilha"].drop_duplicates(subset="id").copy()
    siglas = {v: k for k, v in mercado.NOMES_POSICAO.items()}
    texto = t["posicao"].str.strip().str.lower()
    t["posicao"] = texto.map(lambda v: siglas.get(v, v.upper()))
    t["pe"] = t["pe"].str.strip().str.lower()
    return t


def _posicao(rng) -> str:
    return str(rng.choice(mercado.POSICOES))


def linhas_repetidas(d: Dados, rng) -> Gabarito:
    df = d.tabelas["planilha"]
    return Gabarito(
        int(df.duplicated().sum()),
        erros_comuns=[
            (int(df.duplicated("id").sum()), "Esse é o total de ids repetidos, mesmo quando o texto muda. Conte só linhas idênticas."),
            (int(df.duplicated(keep=False).sum()), "Você contou também a primeira ocorrência de cada linha repetida."),
        ],
    )  # fmt: skip


def ausentes_altura(d: Dados, rng) -> Gabarito:
    coluna = str(rng.choice(["altura_cm", "peso_kg"]))
    df = d.tabelas["planilha"]
    sem_copias = int(df.drop_duplicates()[coluna].isna().sum())
    certo = int(df[coluna].isna().sum())
    comuns = [(sem_copias, "Você tirou as repetições antes. A pergunta é sobre a tabela do jeito que veio.")]
    return Gabarito(certo, textos={"coluna": coluna}, erros_comuns=[c for c in comuns if c[0] != certo])


def coluna_mais_ausentes(d: Dados, rng) -> Gabarito:
    vazios = d.tabelas["planilha"].isna().sum()
    certos = mercado.empates(vazios)
    return Gabarito(certos[0], aceitos=certos)


def total_ausentes(d: Dados, rng) -> Gabarito:
    df = d.tabelas["planilha"]
    por_linha = int(df.isna().any(axis=1).sum())
    certo = int(df.isna().sum().sum())
    comuns = [(por_linha, "Esse é o número de linhas com algum vazio. A pergunta pede as células.")]
    return Gabarito(certo, erros_comuns=[c for c in comuns if c[0] != certo])


def jogadores_distintos(d: Dados, rng) -> Gabarito:
    df = d.tabelas["planilha"]
    return Gabarito(
        int(df["id"].nunique()),
        erros_comuns=[
            (len(df), "Esse é o total de linhas. Há jogadores que aparecem mais de uma vez."),
            (len(df.drop_duplicates()), "Você tirou só as linhas idênticas. Há repetições com o nome escrito diferente."),
            (int(df["nome"].nunique()), "O mesmo nome aparece com maiúsculas diferentes. Há uma coluna mais confiável."),
        ],
    )  # fmt: skip


def linhas_sem_repetidas(d: Dados, rng) -> Gabarito:
    df = d.tabelas["planilha"]
    comuns = [(int(df["id"].nunique()), "Você deixou uma linha por id. A pergunta pede só tirar as cópias idênticas.")]
    return Gabarito(len(df.drop_duplicates()), erros_comuns=comuns)


def ids_repetidos(d: Dados, rng) -> Gabarito:
    df = d.tabelas["planilha"]
    contagem = df["id"].value_counts()
    comuns = [(int(df["id"].duplicated().sum()), "Esse é o total de linhas a mais. A pergunta pede quantos ids.")]
    certo = int((contagem > 1).sum())
    return Gabarito(certo, erros_comuns=[c for c in comuns if c[0] != certo])


def copias_com_texto_diferente(d: Dados, rng) -> Gabarito:
    df = d.tabelas["planilha"]
    return Gabarito(len(df.drop_duplicates()) - int(df["id"].nunique()))


def quantos_na_posicao(d: Dados, rng) -> Gabarito:
    p = _posicao(rng)
    t = _limpa(d)
    sem_padronizar = int(
        (d.tabelas["planilha"].drop_duplicates(subset="id")["posicao"] == mercado.NOMES_POSICAO[p]).sum()
    )
    certo = int((t["posicao"] == p).sum())
    comuns = [(sem_padronizar, "Você contou só uma das formas de escrever a posição. Padronize antes.")]
    return Gabarito(
        certo, textos={"posicao": mercado.nome_posicao(p)}, erros_comuns=[c for c in comuns if c[0] != certo]
    )


def posicao_mais_comum(d: Dados, rng) -> Gabarito:
    siglas = mercado.empates(_limpa(d)["posicao"].value_counts())
    aceitos = siglas + [mercado.NOMES_POSICAO[s] for s in siglas]
    return Gabarito(siglas[0], aceitos=aceitos)


def altura_media_posicao(d: Dados, rng) -> Gabarito:
    p = _posicao(rng)
    t = _limpa(d)
    certo = round(float(t.loc[t["posicao"] == p, "altura_cm"].mean()), 1)
    return Gabarito(certo, textos={"posicao": mercado.nome_posicao(p)})


def quantos_canhotos(d: Dados, rng) -> Gabarito:
    t = _limpa(d)
    bruto = int((d.tabelas["planilha"].drop_duplicates(subset="id")["pe"] == "esquerdo").sum())
    certo = int((t["pe"] == "esquerdo").sum())
    comuns = [(bruto, "Você contou só o texto já certinho. Tire espaços e maiúsculas antes.")]
    return Gabarito(certo, erros_comuns=[c for c in comuns if c[0] != certo])
