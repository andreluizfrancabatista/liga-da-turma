"""Regras das ligas: ciclo de vida, vagas e clubes bots. As funções não fazem commit."""

import random
import secrets

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from app.dados import clubes_bots, escudos
from app.erros import ErroApi
from app.esquemas import ConfiguracoesLiga
from app.modelos import Aluno, Clube, Jogador, Liga, Professor, Rodada, StatusLiga, Universo
from app.seguranca import agora
from app.servicos import nomes

# Sem caracteres que se confundem quando o código é ditado ou projetado (0/O, 1/I/L, U/V)
ALFABETO_CODIGO = "ABCDEFGHJKMNPQRSTWXYZ23456789"
P, A, E, Q = StatusLiga.PREPARACAO, StatusLiga.ATIVA, StatusLiga.ENCERRADA, StatusLiga.ARQUIVADA


def exigir_status(liga: Liga, *permitidos: StatusLiga) -> None:
    if liga.status not in permitidos:
        raise ErroApi("status_nao_permite")


def normalizar_codigo(codigo: str) -> str:
    return "".join(c for c in codigo.upper() if c.isalnum())


def _novo_codigo(db: Session) -> str:
    while True:
        codigo = "".join(secrets.choice(ALFABETO_CODIGO) for _ in range(6))
        if db.scalar(select(Liga.id).where(Liga.codigo == codigo)) is None:
            return codigo


def _nome_liga(nome: str) -> str:
    return nomes.limpar(nome, maximo=100)


def carregar(db: Session, liga_id: int, *, travar: bool = False) -> Liga | None:
    """Com travar=True, operações simultâneas na mesma liga esperam a vez (vagas e nomes de clube)."""
    consulta = select(Liga).where(Liga.id == liga_id).options(selectinload(Liga.clubes).selectinload(Clube.aluno))
    if travar:
        consulta = consulta.with_for_update(of=Liga).execution_options(populate_existing=True)
    return db.scalar(consulta)


# ------------------------------------------------------------ clubes
def alunos(liga: Liga) -> list[Aluno]:
    return [c.aluno for c in liga.clubes if c.aluno is not None]


def bots(liga: Liga) -> list[Clube]:
    return [c for c in liga.clubes if c.aluno is None]


def _criar_bots(liga: Liga, quantidade: int) -> None:
    usadas = {c.nome_chave for c in liga.clubes}
    for nome, cor1, cor2 in clubes_bots.sortear(quantidade, usadas, nomes.chave):
        liga.clubes.append(Clube(nome=nome, nome_chave=nomes.chave(nome), cor_primaria=cor1, cor_secundaria=cor2))


def ajustar_tamanho(liga: Liga, alvo: int) -> None:
    """Deixa a liga com `alvo` clubes, criando ou removendo bots. Só antes da primeira partida."""
    exigir_status(liga, P)
    diferenca = alvo - len(liga.clubes)
    if diferenca > 0:
        _criar_bots(liga, diferenca)
    elif diferenca < 0:
        livres = bots(liga)
        if len(livres) < -diferenca:
            raise ErroApi("tamanho_menor_que_alunos")
        for clube in livres[diferenca:]:
            liga.clubes.remove(clube)


def conferir_nome_livre(liga: Liga, nome: str, ignorar: Clube | None = None) -> None:
    alvo = nomes.chave(nome)
    if any(c.nome_chave == alvo for c in liga.clubes if c is not ignorar):
        raise ErroApi("nome_clube_em_uso")


def renomear_clube(liga: Liga, clube: Clube, nome: str) -> None:
    nome = nomes.validar_nome_clube(nome)
    conferir_nome_livre(liga, nome, ignorar=clube)
    clube.nome, clube.nome_chave = nome, nomes.chave(nome)


def ocupar_vaga(liga: Liga, nome_clube: str, nome_aluno: str, pin_hash: str) -> Aluno:
    """O aluno assume um clube bot. Com a liga em andamento, herda a campanha do clube."""
    if liga.status not in (P, A):
        raise ErroApi("liga_fechada")
    nome_clube = nomes.validar_nome_clube(nome_clube)
    nome_aluno = nomes.limpar(nome_aluno, maximo=100)
    conferir_nome_livre(liga, nome_clube)
    if not bots(liga):
        if liga.status is not P:
            raise ErroApi("liga_cheia")
        if len(liga.clubes) >= 60:
            raise ErroApi("liga_cheia")
        ajustar_tamanho(liga, len(liga.clubes) + 2)
    clube = random.choice(bots(liga))
    clube.nome, clube.nome_chave = nome_clube, nomes.chave(nome_clube)
    clube.aluno = Aluno(nome=nome_aluno, pin_hash=pin_hash)
    return clube.aluno


def remover_aluno(db: Session, liga: Liga, aluno: Aluno) -> None:
    """Apaga os dados do aluno. O clube continua na liga como bot, com nome novo e a mesma campanha."""
    clube = aluno.clube
    usadas = {c.nome_chave for c in liga.clubes}
    [(nome, cor1, cor2)] = clubes_bots.sortear(1, usadas, nomes.chave)
    clube.nome, clube.nome_chave, clube.cor_primaria, clube.cor_secundaria = nome, nomes.chave(nome), cor1, cor2
    clube.escudo = escudos.sortear()
    db.delete(aluno)


# ------------------------------------------------------------ ciclo de vida
def criar(db: Session, professor: Professor, nome: str, configuracoes: ConfiguracoesLiga) -> Liga:
    liga = Liga(
        professor_id=professor.id,
        nome=_nome_liga(nome),
        codigo=_novo_codigo(db),
        segredo=secrets.token_hex(32),
        status=P,
        configuracoes=configuracoes.model_dump(),
    )
    db.add(liga)
    ajustar_tamanho(liga, configuracoes.tamanho)
    db.flush()
    return liga


def editar(liga: Liga, nome: str | None, configuracoes: ConfiguracoesLiga | None) -> None:
    exigir_status(liga, P, A, E)
    if nome is not None:
        liga.nome = _nome_liga(nome)
    if configuracoes is not None:
        # Só o que veio no pedido: salvar a tabela de XP não mexe no número de clubes, e vice-versa
        mudancas = configuracoes.model_dump(exclude_unset=True)
        if mudancas.keys() & {"tamanho", "bots_reserva"}:
            exigir_status(liga, P)
        if "supercopa_k" in mudancas and (liga.configuracoes or {}).get("homologada_em"):
            raise ErroApi("semestre_homologado")  # a Supercopa já foi sorteada com o k de antes
        if "tamanho" in mudancas:
            ajustar_tamanho(liga, configuracoes.tamanho)
        liga.configuracoes = liga.configuracoes | mudancas


def ativar(db: Session, liga: Liga) -> None:
    exigir_status(liga, P)
    faltam = liga.configuracoes["bots_reserva"] - len(bots(liga))
    if faltam > 0:
        ajustar_tamanho(liga, min(60, len(liga.clubes) + faltam + faltam % 2))
    liga.status, liga.ativada_em = A, agora()


def encerrar(db: Session, liga: Liga) -> None:
    exigir_status(liga, A)
    liga.status, liga.encerrada_em = E, agora()


def arquivar(liga: Liga) -> None:
    exigir_status(liga, P, A, E)
    liga.status_antes_de_arquivar = liga.status.value
    liga.status, liga.arquivada_em = Q, agora()


def desarquivar(liga: Liga) -> None:
    exigir_status(liga, Q)
    liga.status = StatusLiga(liga.status_antes_de_arquivar)
    liga.status_antes_de_arquivar = liga.arquivada_em = None


def trocar_codigo(db: Session, liga: Liga) -> None:
    exigir_status(liga, P, A)
    liga.codigo = _novo_codigo(db)


def confirmar_nome(liga: Liga, digitado: str) -> None:
    if digitado.strip() != liga.nome:
        raise ErroApi("confirmacao_incorreta")


def resetar(db: Session, liga: Liga, manter_alunos: bool) -> None:
    """Volta a liga para 'em preparação'. Sorteia novo segredo: as próximas missões terão dados novos.

    Missões, pacotes, entregas, relatórios, XP e os estaduais (com elencos e caixa) são apagados.
    """
    exigir_status(liga, P, A, E)
    db.execute(delete(Rodada).where(Rodada.liga_id == liga.id))
    db.execute(delete(Universo).where(Universo.liga_id == liga.id))
    db.execute(delete(Jogador).where(Jogador.clube_id.in_([c.id for c in liga.clubes])))
    if not manter_alunos:
        liga.clubes.clear()
        db.flush()
    liga.segredo = secrets.token_hex(32)
    liga.status = P
    liga.ativada_em = liga.encerrada_em = None
    if not manter_alunos:
        ajustar_tamanho(liga, liga.configuracoes["tamanho"])
