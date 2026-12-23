"""Dados das missões do modo carreira: uma amostra da base de jogadores para cada aluno.

Cada pacote recebe de 400 a 600 jogadores sorteados da base da turma. Assim os colegas não trocam
respostas, e os números continuam sendo os do mercado do jogo. A camada verdadeira (nota, potencial e
propensão a lesão) fica no `oculto`: é com ela que as missões de modelo conferem as previsões.
"""

import numpy as np
import pandas as pd

from app.modulos.base import Contexto

CADASTRO = ["id", "nome", "posicao", "idade", "altura_cm", "peso_kg", "pe", "reputacao", "valor", "salario"]
CONTAGENS = ["jogos", "minutos", "gols", "assistencias", "passes", "passes_certos", "desarmes", "lesoes"]
POSICOES = ["GOL", "ZAG", "LAT", "VOL", "MEI", "ATA"]
NOMES_POSICAO = {"GOL": "goleiro", "ZAG": "zagueiro", "LAT": "lateral", "VOL": "volante", "MEI": "meia",
                 "ATA": "atacante"}  # fmt: skip
MINUTOS_MINIMOS = 900  # para indicadores por 90 minutos: quem jogou pouco engana


def amostra(ctx: Contexto, minimo: int = 400, maximo: int = 600) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(cadastro, temporadas, verdade) de uma amostra sorteada da base, na ordem do id."""
    atletas = ctx.atletas
    n = int(ctx.rng.integers(minimo, maximo + 1))
    escolhidos = sorted(ctx.rng.choice(len(atletas), n, replace=False))
    linhas, temporadas, verdade = [], [], []
    for k in escolhidos:
        a = atletas[k]
        p = a.publico()
        linhas.append({c: p[c] for c in CADASTRO})
        temporadas += [{"id": p["id"], **h} for h in p["historico"]]
        verdade.append({"id": p["id"], "nota": a.nota, "potencial": a.potencial, "propensao": a.jogador.propensao})
    cadastro = pd.DataFrame(linhas)
    cadastro["reputacao"] = cadastro["reputacao"].round(1)
    temporadas = pd.DataFrame(temporadas)[["id", "temporada", *CONTAGENS]]
    return cadastro, temporadas, pd.DataFrame(verdade)


def totais(temporadas: pd.DataFrame) -> pd.DataFrame:
    """Soma das três temporadas, um jogador por linha."""
    return temporadas.groupby("id", as_index=False)[CONTAGENS].sum()


def por_90(cadastro: pd.DataFrame, temporadas: pd.DataFrame) -> pd.DataFrame:
    """Cadastro com os totais das três temporadas e os indicadores por 90 minutos (quem tem minutos)."""
    t = cadastro.merge(totais(temporadas), on="id", how="left")
    noventas = t["minutos"] / 90
    for coluna in ("gols", "assistencias", "desarmes", "passes"):
        t[f"{coluna}_90"] = np.where(noventas > 0, t[coluna] / noventas.where(noventas > 0, 1), 0.0)
    t["taxa_passe"] = np.where(t["passes"] > 0, t["passes_certos"] / t["passes"].where(t["passes"] > 0, 1), 0.0)
    return t


def reais(valor: float) -> str:
    """R$ no formato brasileiro, para os enunciados."""
    return f"{int(round(valor)):,}".replace(",", ".")


def nome_posicao(p: str) -> str:
    return f"{NOMES_POSICAO[p]} ({p})"


def empates(serie: pd.Series, maior: bool = True, casas: int | None = None) -> list:
    """Rótulos empatados no maior (ou menor) valor, arredondando se pedido."""
    s = serie.round(casas) if casas is not None else serie
    alvo = s.max() if maior else s.min()
    return [i.item() if hasattr(i, "item") else i for i in s[s == alvo].index]


def gabarito_previsoes(metrica: str, ids, reais, baseline, referencia, rng, minimo_por_classe: int = 5):
    """Gabarito do tipo previsoes. Em classificação, cada metade precisa ter as duas classes em número razoável."""
    from app.modulos import metricas
    from app.modulos.base import Gabarito, Indefinida

    valor = metricas.gabarito(metrica, ids, reais, baseline, referencia, rng)
    if metricas.METRICAS[metrica][2] or metrica in ("auc", "precisao_media"):
        publico, reais = np.array(valor["publico"]), np.asarray(reais)
        for metade in (publico, ~publico):
            if min(reais[metade].sum(), (1 - reais[metade]).sum()) < minimo_por_classe:
                raise Indefinida
    for metade in ("publico", "privado"):  # o modelo de referência precisa ganhar do baseline nas duas metades
        if not metricas.melhor(metrica, valor["referencia"][metade], valor["baseline"][metade]) or (
            valor["referencia"][metade] == valor["baseline"][metade]
        ):
            raise Indefinida
    return Gabarito(valor, textos={"metrica": metricas.METRICAS[metrica][0]})
