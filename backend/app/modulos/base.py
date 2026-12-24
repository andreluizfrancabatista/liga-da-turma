"""Peças comuns dos geradores: o que eles recebem e o que devolvem."""

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


class Indefinida(Exception):
    """Com estes dados a pergunta não tem resposta única. O sorteio tenta outra variação."""


@dataclass
class Contexto:
    rng: np.random.Generator
    mercado: pd.DataFrame  # a base de jogadores como o aluno vê (missão de abertura)
    atletas: tuple  # a base inteira, com a camada verdadeira (só no servidor)


@dataclass
class Dados:
    tabelas: dict[str, pd.DataFrame]  # o que o aluno recebe
    oculto: dict = field(default_factory=dict)  # apoio para os gabaritos; nunca sai do servidor


@dataclass
class Gabarito:
    """`valor` é a resposta certa. Com `aceitos`, qualquer uma serve (empates).

    `erros_comuns` são pares (resposta errada típica, explicação): se o aluno enviar uma delas,
    recebe a explicação no lugar da mensagem genérica. A explicação nunca revela a resposta.
    """

    valor: object = None
    aceitos: list | None = None
    textos: dict = field(default_factory=dict)
    erros_comuns: list[tuple[object, str]] = field(default_factory=list)


def mais_altos(serie: pd.Series) -> list:
    """Índices empatados no maior valor."""
    return [i.item() if hasattr(i, "item") else i for i in serie[serie == serie.max()].index]
