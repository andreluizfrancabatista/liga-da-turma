"""Liga da turma: biblioteca para usar no Google Colab.

    import liga

    liga.conectar()             # pede o token, que fica na aba Missões do jogo
    liga.tarefas()              # as tarefas da missão e a sua situação
    liga.tabelas()              # as tabelas disponíveis e o significado das colunas
    df = liga.dados("cadastro") # uma tabela, como DataFrame
    liga.enunciado("t1")        # o que a tarefa pede
    liga.dica("t1")             # uma dica por vez, sem perder XP
    liga.enviar("t1", resposta) # corrige na hora; vale a melhor entrega

Modo carreira:

    liga.conectar(missao=2)     # as tarefas da missão 2 (cada notebook já traz a sua)
    liga.carreira()             # caixa, série e nível do scouting
    base = liga.mercado()       # a base de jogadores (colunas conforme o nível do scouting)
    temps = liga.temporadas()   # estatísticas por temporada; junte pela coluna id
    liga.meu_elenco()           # o seu elenco, com valor e salário
    liga.scouting([12, 345], "Por que estes jogadores...")  # relatório que destrava as contratações
"""

from liga._api import ErroLiga
from liga._sessao import (
    baixar,
    carreira,
    conectar,
    dados,
    dica,
    enunciado,
    enviar,
    mercado,
    meu_elenco,
    missao,
    scouting,
    tabelas,
    tarefas,
    temporadas,
)

__all__ = [
    "ErroLiga", "baixar", "carreira", "conectar", "dados", "dica", "enunciado", "enviar", "mercado", "meu_elenco", "missao",
    "scouting", "tabelas", "tarefas", "temporadas",
]  # fmt: skip
__version__ = "1.3.0"
