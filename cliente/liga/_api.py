"""Conversa com o servidor e transforma qualquer falha numa mensagem que o aluno entende."""

import os

import requests

URL_PADRAO = "https://andrebatista.dev.br/liga-da-turma"
# Aumente junto com VERSAO_MINIMA do servidor quando uma mudança na API exigir biblioteca nova
VERSAO_API = 2
SEGUNDOS = 60

MENSAGENS = {
    "token_invalido": "O token não é válido ou foi trocado. Copie o atual na aba Missões do jogo e use liga.conectar().",
    "liga_nao_ativa": "A liga não está ativa: o professor ainda não a iniciou ou ela já foi encerrada.",
    "modulo_indisponivel": "Este módulo ainda não tem tarefas no Colab.",
    "nao_encontrado": "Não encontrei isso nesta missão. Confira o nome com liga.tarefas() e liga.tabelas().",
    "dados_invalidos": "O servidor não conseguiu ler a resposta. Confira se não há valores infinitos.",
    "muitas_tentativas": "Muitos envios seguidos. Espere {minutos} min e tente de novo.",
    "missao_nao_liberada": "Esta missão ainda não foi liberada pelo professor.",
    "missao_no_jogo": "A Festa da torcida acontece no próprio jogo, na aba Carreira.",
    "tarefa_de_scouting": "Esta tarefa se completa sozinha quando você envia o primeiro relatório com liga.scouting().",
    "sem_universo": "Você ainda não escolheu o seu estado. Escolha na aba Carreira do jogo.",
    "alvos_invalidos": "Informe de 1 a {maximo} ids de jogadores da base (coluna id de liga.mercado()).",
    "relatorio_curto": "Escreva uma justificativa um pouco maior: por que estes jogadores?",
    "semestre_homologado": "O professor já homologou o semestre: as missões estão fechadas e a nota é definitiva.",
}


class ErroLiga(Exception):
    """Erro com uma mensagem para o aluno."""

    def _render_traceback_(self):
        # No Colab e no Jupyter, mostra só a mensagem, sem a pilha de chamadas da biblioteca
        return [f"Liga da turma: {self}"]


class Servidor:
    def __init__(self, token: str, url: str | None = None):
        self.url = (url or os.environ.get("LIGA_URL") or URL_PADRAO).rstrip("/") + "/api/v1/colab/"
        self.http = requests.Session()
        self.http.headers.update({"Authorization": f"Bearer {token}", "X-Liga-Cliente": str(VERSAO_API)})

    def pedir(self, metodo: str, caminho: str, corpo=None) -> requests.Response:
        try:
            r = self.http.request(metodo, self.url + caminho, json=corpo, timeout=SEGUNDOS)
        except requests.RequestException as erro:
            raise ErroLiga("Não consegui falar com o servidor do jogo. Tente de novo em instantes.") from erro
        if r.ok:
            return r
        if r.status_code == 413:
            raise ErroLiga("A resposta é grande demais. Envie só as colunas pedidas.")
        try:
            falha = r.json()
            mensagem = MENSAGENS[falha["erro"]].format(**falha["detalhes"])
        except (ValueError, KeyError, TypeError):
            mensagem = f"O servidor respondeu com um erro ({r.status_code}). Tente de novo em instantes."
        raise ErroLiga(mensagem)
