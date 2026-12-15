"""Liga da turma: biblioteca para usar no Google Colab.

    import liga

    liga.conectar()             # pede o token, que fica na aba Rodada do jogo
    liga.tarefas()              # as tarefas da rodada e a sua situação
    liga.tabelas()              # as tabelas disponíveis e o significado das colunas
    df = liga.dados("cadastro") # uma tabela, como DataFrame
    liga.enunciado("t1")        # o que a tarefa pede
    liga.dica("t1")             # uma dica por vez, sem perder XP
    liga.enviar("t1", resposta) # corrige na hora; vale a melhor entrega
"""

from liga._api import ErroLiga
from liga._sessao import baixar, conectar, dados, dica, enunciado, enviar, tabelas, tarefas

__all__ = ["ErroLiga", "baixar", "conectar", "dados", "dica", "enunciado", "enviar", "tabelas", "tarefas"]
__version__ = "1.0.0"
