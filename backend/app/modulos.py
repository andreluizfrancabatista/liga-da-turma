"""Módulos de conteúdo, na ordem sugerida. Títulos e decisões: modulos.<id> em pt-BR.json.

A etapa 3 acrescenta a cada um o arquivo de configuração e os geradores de tarefas.
"""

MODULOS = (
    "limpeza-1",
    "limpeza-2",
    "visualizacao",
    "correlacao",
    "atributos",
    "regressao-linear",
    "regressao-logistica",
    "knn",
    "arvore",
    "random-forest",
    "agrupamento",
    "pycaret",
    "extra",
)


def sugerido(vezes: dict[str, int]) -> str | None:
    """O primeiro da ordem que a liga ainda não rodou. É só um destaque: o professor escolhe qualquer um."""
    return next((m for m in MODULOS if not vezes.get(m)), None)
