"""Gols esperados de uma partida a partir da força dos dois times (na carreira, o placar já vem definido)."""

import math

GOLS_MEDIOS = 1.25
MANDO = 0.20


def gols_esperados(forca_mandante: float, forca_visitante: float) -> tuple[float, float]:
    vantagem = MANDO / 2 + forca_mandante - forca_visitante
    return GOLS_MEDIOS * math.exp(vantagem), GOLS_MEDIOS * math.exp(-vantagem)
