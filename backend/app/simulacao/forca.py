"""Força de um clube = base igual para todos + decisão da rodada + forma recente, com efeitos limitados."""

import math

GOLS_MEDIOS = 1.25
MANDO = 0.20
EFEITO_DECISAO = 0.16
EFEITO_FORMA = 0.04
PIOR_DECISAO = -0.33  # a neutra vale 0 e a ótima vale 1


def forma(pontos: list[int]) -> float:
    """De -1 a 1, a partir dos pontos (0, 1 ou 3) de cada partida, da mais antiga à mais recente."""
    valor = 0.0
    for p in pontos:
        valor = 0.7 * valor + 0.3 * {0: -1.0, 1: -0.2, 3: 1.0}[p]
    return valor


def forca(qualidade_decisao: float, pontos: list[int]) -> float:
    qualidade = min(1.0, max(PIOR_DECISAO, qualidade_decisao))
    return EFEITO_DECISAO * qualidade + EFEITO_FORMA * forma(pontos)


def gols_esperados(forca_mandante: float, forca_visitante: float) -> tuple[float, float]:
    vantagem = MANDO / 2 + forca_mandante - forca_visitante
    return GOLS_MEDIOS * math.exp(vantagem), GOLS_MEDIOS * math.exp(-vantagem)
