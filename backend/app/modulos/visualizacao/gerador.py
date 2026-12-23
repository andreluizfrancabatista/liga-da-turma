"""Missão 4: gráficos de barras, histogramas com faixas dadas e dispersão, com perguntas que o gráfico responde."""

import pandas as pd

from app.modulos import mercado
from app.modulos.base import Contexto, Dados, Gabarito, Indefinida

COLUNAS = ["id", "nome", "posicao", "idade", "altura_cm", "peso_kg", "pe", "reputacao", "valor", "jogos", "minutos",
           "gols", "assistencias"]  # fmt: skip


def gerar(ctx: Contexto) -> Dados:
    cadastro, temporadas, _ = mercado.amostra(ctx)
    ultima = temporadas[temporadas["temporada"] == 3]
    t = cadastro.merge(ultima, on="id")[COLUNAS]
    return Dados({"observados": t.reset_index(drop=True)})


def decisao(dados: Dados) -> list:
    return []


def _o(d: Dados) -> pd.DataFrame:
    return d.tabelas["observados"]


def _unico(serie: pd.Series, maior: bool = True) -> str:
    """O rótulo do maior (ou menor); se a diferença para o segundo for mínima, a variação não vale para este pacote."""
    s = serie.sort_values(ascending=not maior)
    if len(s) > 1 and abs(s.iloc[0] - s.iloc[1]) < 1e-6 * max(1, abs(s.iloc[0])):
        raise Indefinida
    return str(s.index[0])


def barra_valor_medio(d: Dados, rng) -> Gabarito:
    medias = _o(d).groupby("posicao")["valor"].mean()
    mediana = _o(d).groupby("posicao")["valor"].median().idxmax()
    certo = _unico(medias)
    comuns = [(mediana, "Essa é a posição com a maior mediana. A pergunta pede a média.")]
    return Gabarito(certo, erros_comuns=[c for c in comuns if c[0] != certo])


def barra_gols_medios(d: Dados, rng) -> Gabarito:
    o = _o(d)
    return Gabarito(_unico(o[o["posicao"] != "ATA"].groupby("posicao")["gols"].mean()))


def barra_idade_media(d: Dados, rng) -> Gabarito:
    maior = bool(rng.random() < 0.5)
    medias = _o(d).groupby("posicao")["idade"].mean()
    return Gabarito(_unico(medias, maior), textos={"lado": "mais alta" if maior else "mais baixa"})


def barra_pe(d: Dados, rng) -> Gabarito:
    pe = str(rng.choice(["esquerdo", "ambos"]))
    return Gabarito(int((_o(d)["pe"] == pe).sum()), textos={"pe": f'"{pe}"'})


def _faixas(bins: list[int], unidade: str = "") -> str:
    return ", ".join(f"{a} a {b}{unidade}" for a, b in zip(bins, bins[1:], strict=False))


def _contagem(serie: pd.Series, bins: list[int]) -> pd.Series:
    return pd.cut(serie, bins=bins, right=False).value_counts().sort_index()


def hist_idade(d: Dados, rng) -> Gabarito:
    passo = int(rng.choice([3, 4, 5]))
    bins = list(range(16, 41, passo))
    if bins[-1] < 40:
        bins.append(bins[-1] + passo)
    contagem = _contagem(_o(d)["idade"], bins)
    return Gabarito(int(contagem.max()), textos={"faixas": _faixas(bins)})


def hist_valor(d: Dados, rng) -> Gabarito:
    bins = [0, 50, 100, 200, 500, 1000, 100000]
    i = int(rng.integers(1, 5))
    contagem = _contagem(_o(d)["valor"] / 1000, bins)
    texto = ", ".join(f"{a} a {b}" for a, b in zip(bins[:-1], bins[1:-1] + ["mais"], strict=True))
    texto = texto.replace("1000 a mais", "1000 ou mais")
    return Gabarito(int(contagem.iloc[i]), textos={"faixas": texto, "faixa": f"{bins[i]} a {bins[i + 1]} mil"})


def hist_minutos(d: Dados, rng) -> Gabarito:
    passo = int(rng.choice([500, 600, 750]))
    bins = list(range(0, 3600, passo))
    if bins[-1] < 3420:
        bins.append(bins[-1] + passo)
    bins[-1] = max(bins[-1], 3421)
    contagem = _contagem(_o(d)["minutos"], bins)
    ordem = contagem.sort_values(ascending=False)
    if ordem.iloc[0] == ordem.iloc[1]:
        raise Indefinida
    return Gabarito(int(ordem.index[0].left), textos={"faixas": _faixas(bins)})


def hist_altura(d: Dados, rng) -> Gabarito:
    passo = int(rng.choice([5, 6]))
    bins = list(range(160, 210, passo))
    if bins[-1] < 204:
        bins.append(bins[-1] + passo)
    contagem = _contagem(_o(d)["altura_cm"], bins)
    i = int(rng.integers(2, len(bins) - 3))
    return Gabarito(int(contagem.iloc[i]), textos={"faixas": _faixas(bins), "faixa": f"{bins[i]} a {bins[i + 1]}"})


def disp_jovens_promessas(d: Dados, rng) -> Gabarito:
    o = _o(d)
    idade, rep = int(rng.choice([21, 22, 23])), int(rng.choice([55, 60, 65]))
    certo = int(((o["idade"] < idade) & (o["reputacao"] > rep)).sum())
    if certo == 0:
        raise Indefinida
    return Gabarito(certo, textos={"idade": idade, "reputacao": rep})


def disp_muito_tempo_poucos_gols(d: Dados, rng) -> Gabarito:
    a = _o(d)[_o(d)["posicao"] == "ATA"]
    minutos, gols = int(rng.choice([1500, 1800, 2000])), int(rng.choice([3, 4, 5]))
    certo = int(((a["minutos"] > minutos) & (a["gols"] < gols)).sum())
    if certo == 0:
        raise Indefinida
    return Gabarito(certo, textos={"minutos": minutos, "gols": gols})


def disp_caros_sem_gols(d: Dados, rng) -> Gabarito:
    p = str(rng.choice(["MEI", "ATA"]))
    gols = int(rng.choice([1, 2, 3]))
    o = _o(d)
    filtro = o[(o["posicao"] == p) & (o["gols"] <= gols)].set_index("nome")["valor"]
    if filtro.empty:
        raise Indefinida
    certos = mercado.empates(filtro)
    return Gabarito(certos[0], aceitos=certos, textos={"posicao": f"{mercado.NOMES_POSICAO[p]}s ({p})", "gols": gols})


def disp_altura_peso(d: Dados, rng) -> Gabarito:
    o = _o(d)
    altura, peso = int(rng.choice([185, 188, 190])), int(rng.choice([78, 80, 82]))
    certo = int(((o["altura_cm"] > altura) & (o["peso_kg"] < peso)).sum())
    if certo == 0:
        raise Indefinida
    return Gabarito(certo, textos={"altura": altura, "peso": peso})
