"""Pontos corridos pelo método do círculo, em ciclos de turno e returno que se repetem sem fim.

Em cada jornada todos os clubes jogam uma vez. Assim, a liga pode ser encerrada a qualquer momento
com todos tendo o mesmo número de partidas.
"""


def confrontos(total: int, jornada: int) -> list[tuple[int, int]]:
    """Pares (mandante, visitante) da jornada (a primeira é 1), como posições de 0 a total - 1."""
    if total < 2 or total % 2 or jornada < 1:
        raise ValueError("a liga precisa de um número par de clubes e a jornada começa em 1")
    voltas = total - 1
    turno, rodada = divmod((jornada - 1) % (2 * voltas), voltas)
    # A posição fixa (a última) alterna o mando; os demais pares alternam conforme a distância no círculo
    pares = [(voltas, rodada) if rodada % 2 else (rodada, voltas)]
    for k in range(1, total // 2):
        a, b = (rodada + k) % voltas, (rodada - k) % voltas
        pares.append((a, b) if k % 2 else (b, a))
    return [(b, a) for a, b in pares] if turno else pares
