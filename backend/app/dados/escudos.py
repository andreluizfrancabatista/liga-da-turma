"""Peças do editor de escudo. A lista é a mesma do frontend (frontend/src/escudo/pecas.json); um teste confere.

O desenho das formas e dos padrões fica no frontend, em vetor, para usar as cores do clube. Os símbolos são
imagens em frontend/public/arte/escudo/ (veja o SPRITES.md).
"""

import random

FORMAS = ("classico", "frances", "redondo", "hexagono", "losango", "flamula")
PADROES = ("liso", "listras", "faixa_diagonal", "metade", "cruz", "xadrez", "faixa_horizontal", "chevron")
SIMBOLOS = (
    "nenhum", "bola", "estrela", "raio", "coroa", "leao", "aguia", "lobo", "touro", "tubarao", "coruja",
    "castelo", "ancora", "arvore", "montanha", "chama", "onda", "engrenagem", "grafico",
)  # fmt: skip
CORES_SIMBOLO = ("primaria", "secundaria", "branco", "preto")


def sortear(gerador: random.Random | None = None) -> dict:
    """Escudo de clube bot, ou o inicial de quem entra na liga (o aluno pode trocar depois)."""
    g = gerador or random
    return {
        "forma": g.choice(FORMAS),
        "padrao": g.choice(PADROES),
        "simbolo": g.choice(SIMBOLOS[1:]),
        "cor_simbolo": g.choice(("secundaria", "branco")),
        "tamanho_simbolo": "atual",
    }
