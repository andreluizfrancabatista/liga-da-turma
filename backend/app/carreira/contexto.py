"""O que os geradores das missões enxergam: a base de jogadores do mercado (a mesma para a turma toda).

Cada gerador sorteia a sua amostra com o `rng` do pacote, então cada aluno recebe dados próprios.
"""

import numpy as np

from app.carreira import mercado
from app.modelos import Liga
from app.modulos.abertura.gerador import tabela_mercado
from app.modulos.base import Contexto


def montar(liga: Liga, rng: np.random.Generator) -> Contexto:
    base = mercado.base(liga)
    return Contexto(rng=rng, mercado=tabela_mercado(base), atletas=base)
