"""Faixas de aproveitamento: o XP decide a posição do clube na tabela."""

APROVACAO = 60.0
SOBEM = 4
CLUBES = 8
# (aproveitamento mínimo em %, posição)
FAIXAS = ((90, 1), (80, 2), (70, 3), (60, 4), (50, 5), (40, 6), (30, 7), (0, 8))


def aproveitamento(xp_obtido: float, xp_maximo: float) -> float:
    """Em %, de 0 a 100. Sem nada entregue ainda, conta como 0."""
    if xp_maximo <= 0:
        return 0.0
    return max(0.0, min(100.0, 100 * xp_obtido / xp_maximo))


def posicao(aproveitamento_pct: float) -> int:
    for minimo, lugar in FAIXAS:
        if aproveitamento_pct >= minimo:
            return lugar
    return CLUBES


def sobe(lugar: int) -> bool:
    return lugar <= SOBEM


def aprovado(nota: float) -> bool:
    return nota >= APROVACAO
