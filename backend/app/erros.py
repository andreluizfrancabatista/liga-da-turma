"""Erros da API: um código estável, traduzido na interface por src/i18n/pt-BR.json (chave erros.<codigo>)."""

# Lista fechada: um teste confere se a interface tem o texto de cada código.
CODIGOS = {
    "nao_autenticado": 401,
    "login_invalido": 401,
    "token_invalido": 401,
    "requisicao_recusada": 403,
    "nao_encontrado": 404,
    "codigo_liga_invalido": 404,
    "status_nao_permite": 409,
    "rodada_pendente": 409,
    "sem_rodada": 409,
    "liga_fechada": 409,
    "liga_cheia": 409,
    "nome_clube_em_uso": 409,
    "tamanho_menor_que_alunos": 409,
    "confirmacao_incorreta": 422,
    "nome_ofensivo": 422,
    "nome_clube_real": 422,
    "nome_invalido": 422,
    "pin_invalido": 422,
    "pin_obvio": 422,
    "cor_invalida": 422,
    "cores_iguais": 422,
    "dados_invalidos": 422,
    "muitas_tentativas": 429,
    "erro_interno": 500,
}


class ErroApi(Exception):
    def __init__(self, codigo: str, **detalhes):
        self.codigo = codigo
        self.status = CODIGOS[codigo]
        self.detalhes = detalhes
        super().__init__(codigo)
