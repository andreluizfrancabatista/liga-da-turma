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
    "rodada_nao_aberta": 409,
    "modulo_indisponivel": 409,
    "decisao_bloqueada": 409,
    "sem_relatorio": 409,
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
    "escolha_invalida": 422,
    "relatorio_curto": 422,
    "imagem_invalida": 422,
    "imagem_grande": 413,
    "dados_invalidos": 422,
    "muitas_tentativas": 429,
    "estado_invalido": 422,
    "estado_ocupado": 409,
    "universo_ja_existe": 409,
    "sem_universo": 409,
    "caixa_insuficiente": 409,
    "nivel_maximo": 409,
    "ja_contratado": 409,
    "elenco_cheio": 409,
    "elenco_minimo": 409,
    "sem_analise": 409,
    "missao_nao_liberada": 409,
    "missao_no_jogo": 409,
    "prazo_encerrado": 409,
    "tarefa_de_scouting": 409,
    "sem_missoes": 409,
    "semestre_homologado": 409,
    "emprestimo_pendente": 409,
    "emprestimo_respondido": 409,
    "nivel_minimo": 409,
    "alvos_invalidos": 422,
    "erro_interno": 500,
}


class ErroApi(Exception):
    def __init__(self, codigo: str, **detalhes):
        self.codigo = codigo
        self.status = CODIGOS[codigo]
        self.detalhes = detalhes
        super().__init__(codigo)
