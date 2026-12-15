"""Finalizações do clube e do adversário, tiradas das partidas simuladas."""

import pandas as pd

from app.modulos.base import FAIXAS, Campo, Contexto, Dados, Gabarito, Indefinida, faixa, finalizacoes, mais_altos

MINIMO_FINALIZACOES = 15
POSICOES = {"GOL": "goleiro", "ZAG": "zagueiro", "LAT": "lateral", "VOL": "volante", "MEI": "meia", "ATA": "atacante"}


def gerar(ctx: Contexto) -> Dados:
    adversario = finalizacoes(ctx.partidas_adversario, ctx.adversario_id, ctx.nomes)
    return Dados(
        {
            "finalizacoes": finalizacoes(ctx.partidas, ctx.clube_id, ctx.nomes),
            "finalizacoes_adversario": adversario.drop(columns=["jogador", "posicao"]),
        }
    )


def _por_faixa(df: pd.DataFrame) -> pd.Series:
    return faixa(df["minuto"]).value_counts().reindex(FAIXAS)


def _sentido(df: pd.DataFrame, sentido: str) -> pd.DataFrame:
    return df[df["sentido"] == sentido]


# ------------------------------------------------------------ t1: histogramas e faixas
def _faixa_critica(df: pd.DataFrame, trocado: pd.DataFrame, explicacao: str) -> Gabarito:
    certas = mais_altos(_por_faixa(df))
    erradas = [f for f in mais_altos(_por_faixa(trocado)) if f not in certas]
    return Gabarito(aceitos=certas, erros_comuns=[(f, explicacao) for f in erradas])


def faixa_sofridas(d: Dados, rng) -> Gabarito:
    f = d.tabelas["finalizacoes"]
    return _faixa_critica(
        _sentido(f, "contra"),
        _sentido(f, "a favor"),
        "Essa é a faixa em que o seu time mais finaliza. Olhe as sofridas.",
    )


def faixa_sofridas_fora(d: Dados, rng) -> Gabarito:
    f = _sentido(d.tabelas["finalizacoes"], "contra")
    return _faixa_critica(
        f[f["mando"] == "fora"], f, "Essa é a faixa com todas as partidas. Considere só as fora de casa."
    )


def faixa_adversario(d: Dados, rng) -> Gabarito:
    f = d.tabelas["finalizacoes_adversario"]
    return _faixa_critica(
        _sentido(f, "contra"),
        _sentido(f, "a favor"),
        "Essa é a faixa em que o adversário mais ataca. Olhe quando ele sofre.",
    )


def contagem_por_faixa(d: Dados, rng) -> Gabarito:
    f = d.tabelas["finalizacoes"]
    return Gabarito(
        [int(n) for n in _por_faixa(_sentido(f, "contra"))],
        erros_comuns=[
            ([int(n) for n in _por_faixa(_sentido(f, "a favor"))], "Essas são as finalizações do seu time. Conte as sofridas."),
            ([int(n) for n in _por_faixa(f)], "Você contou as finalizações dos dois times. Filtre a coluna sentido."),
        ],
    )  # fmt: skip


# ------------------------------------------------------------ t2: boxplots
def terceiro_quartil(d: Dados, rng) -> Gabarito:
    f = _sentido(d.tabelas["finalizacoes"], "a favor")["distancia_m"]
    return Gabarito(
        round(float(f.quantile(0.75)), 4),
        erros_comuns=[
            (round(float(f.quantile(0.25)), 4), "Esse é o primeiro quartil, a base da caixa. Envie o topo."),
            (round(float(f.median()), 4), "Essa é a mediana, a linha no meio da caixa."),
        ],
    )


def altura_da_caixa(d: Dados, rng) -> Gabarito:
    f = _sentido(d.tabelas["finalizacoes"], "a favor")["distancia_m"]
    return Gabarito(
        round(float(f.quantile(0.75) - f.quantile(0.25)), 4),
        erros_comuns=[
            (
                round(float(f.max() - f.min()), 4),
                "Essa é a amplitude total. A caixa vai do primeiro ao terceiro quartil.",
            )
        ],
    )


def limite_do_bigode(d: Dados, rng) -> Gabarito:
    f = _sentido(d.tabelas["finalizacoes"], "a favor")["xg"]
    q1, q3 = f.quantile(0.25), f.quantile(0.75)
    return Gabarito(
        round(float(q3 + 1.5 * (q3 - q1)), 5),
        erros_comuns=[(round(float(q3), 5), "Esse é o topo da caixa. O limite fica 1,5 x IQR acima dele.")],
    )


def pontos_fora_da_caixa(d: Dados, rng) -> Gabarito:
    f = _sentido(d.tabelas["finalizacoes"], "a favor")["xg"]
    q1, q3 = f.quantile(0.25), f.quantile(0.75)
    iqr = q3 - q1
    return Gabarito(
        int(((f > q3 + 1.5 * iqr) | (f < q1 - 1.5 * iqr)).sum()),
        erros_comuns=[(int((f > q3).sum()), "Você contou tudo acima da caixa. Os pontos soltos ficam além do bigode.")],
    )


# ------------------------------------------------------------ t3: barras e comparação
def origem_dos_gols(d: Dados, rng) -> Gabarito:
    f = _sentido(d.tabelas["finalizacoes"], "a favor")
    gols = f[(f["resultado"] == "gol") & (f["origem"] != "jogada")]["origem"].value_counts()
    if gols.empty:
        raise Indefinida
    return Gabarito(
        aceitos=mais_altos(gols),
        erros_comuns=[("jogada", "A pergunta deixa de fora os gols de jogada. Compare as bolas paradas.")],
    )


def tres_que_mais_finalizam(d: Dados, rng) -> Gabarito:
    contagem = _sentido(d.tabelas["finalizacoes"], "a favor")["jogador"].value_counts()
    if contagem.iloc[:4].duplicated().any():
        raise Indefinida
    return Gabarito(list(contagem.index[:3]))


def posicao_mais_perigosa(d: Dados, rng) -> Gabarito:
    grupos = _sentido(d.tabelas["finalizacoes"], "a favor").groupby("posicao")["xg"].agg(["mean", "size"])
    validos = grupos[grupos["size"] >= MINIMO_FINALIZACOES]
    if len(validos) < 2:
        raise Indefinida
    certas = mais_altos(validos["mean"])
    volume = [p for p in mais_altos(grupos["size"]) if p not in certas]
    return Gabarito(
        aceitos=certas,
        textos={"minimo": MINIMO_FINALIZACOES},
        erros_comuns=[(p, "Essa posição finaliza mais vezes. A pergunta é sobre a média de xG.") for p in volume],
    )


def percentual_no_alvo(d: Dados, rng) -> Gabarito:
    mando = str(rng.choice(["casa", "fora"]))
    f = _sentido(d.tabelas["finalizacoes"], "a favor")
    f = f[f["mando"] == mando]["resultado"]
    certo = float(f.isin(["gol", "defendida"]).mean() * 100)
    return Gabarito(
        round(certo, 4),
        textos={"mando": {"casa": "em casa", "fora": "fora de casa"}[mando]},
        erros_comuns=[
            (round(certo / 100, 4), "O valor está entre 0 e 1. A pergunta pede em porcentagem."),
            (round(float((f == "defendida").mean() * 100), 4), "Os gols também foram no alvo."),
        ],
    )


# ------------------------------------------------------------ decisão
def decisao(d: Dados) -> list[Campo]:
    campos = []
    for nome, tabela, peso in (("marcacao", "finalizacoes", 0.6), ("pressao", "finalizacoes_adversario", 0.4)):
        partes = _por_faixa(_sentido(d.tabelas[tabela], "contra")) / len(_sentido(d.tabelas[tabela], "contra"))
        valores = {f: float(partes[f]) for f in FAIXAS}
        opcoes = [(f, f"{f} min") for f in FAIXAS]
        campos.append(Campo(nome, opcoes, valores, neutro=1 / len(FAIXAS), peso=peso))
    return campos
