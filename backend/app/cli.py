"""Comandos de administração. Na VPS: docker compose exec api python -m app.cli <comando>"""

import argparse
import getpass
import re
import sys

from sqlalchemy import delete, func, select

from app.banco import nova_sessao
from app.modelos import Liga, Professor, Sessao
from app.seguranca import gerar_hash

MINIMO_SENHA = 10


def _pedir_senha() -> str:
    """Pergunta sem mostrar na tela. Sem terminal (testes, scripts), lê uma linha da entrada padrão."""
    if not sys.stdin.isatty():
        senha = sys.stdin.readline().rstrip("\r\n")
    else:
        senha = getpass.getpass(f"Senha (mínimo de {MINIMO_SENHA} caracteres): ")
        if getpass.getpass("Repita a senha: ") != senha:
            sys.exit("As senhas não são iguais. Nada foi alterado.")
    if not MINIMO_SENHA <= len(senha) <= 200:
        sys.exit(f"A senha precisa ter de {MINIMO_SENHA} a 200 caracteres. Nada foi alterado.")
    return senha


def _buscar(db, email: str) -> Professor:
    professor = db.scalar(select(Professor).where(Professor.email == email))
    if professor is None:
        sys.exit(f"Não existe professor com o e-mail {email}.")
    return professor


def criar_professor(db, args) -> None:
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", args.email) or len(args.email) > 254:
        sys.exit("E-mail inválido.")
    if db.scalar(select(Professor.id).where(Professor.email == args.email)):
        sys.exit(f"Já existe professor com o e-mail {args.email}. Para mudar a senha, use trocar-senha.")
    db.add(Professor(email=args.email, nome=args.nome.strip()[:120], senha_hash=gerar_hash(_pedir_senha())))
    print(f"Conta criada para {args.email}.")


def trocar_senha(db, args) -> None:
    professor = _buscar(db, args.email)
    professor.senha_hash = gerar_hash(_pedir_senha())
    db.execute(delete(Sessao).where(Sessao.professor_id == professor.id))
    print("Senha trocada. As sessões abertas foram encerradas.")


def definir_ativo(db, args) -> None:
    professor = _buscar(db, args.email)
    professor.ativo = args.comando == "reativar-professor"
    db.execute(delete(Sessao).where(Sessao.professor_id == professor.id))
    print(f"Conta {args.email}: {'ativa' if professor.ativo else 'desativada'}.")


def listar(db, _args) -> None:
    consulta = select(Professor, func.count(Liga.id)).outerjoin(Liga).group_by(Professor.id).order_by(Professor.id)
    for professor, total in db.execute(consulta):
        print(f"{professor.email}\t{professor.nome}\t{'ativo' if professor.ativo else 'desativado'}\t{total} liga(s)")


def limpar(db, _args) -> None:
    from app.servicos import limpeza

    feito = limpeza.limpar(db)
    print(
        f"Ligas arquivadas excluídas pelo prazo: {feito.get('ligas', 0)}; sessões vencidas: {feito.get('sessoes', 0)}"
    )


def main() -> None:
    leitor = argparse.ArgumentParser(prog="python -m app.cli", description="Administração da Liga da turma")
    comandos = leitor.add_subparsers(dest="comando", required=True)
    for nome, funcao, ajuda in [
        ("criar-professor", criar_professor, "cria uma conta de professor (pede a senha)"),
        ("trocar-senha", trocar_senha, "troca a senha de um professor"),
        ("desativar-professor", definir_ativo, "impede o login, sem apagar as ligas"),
        ("reativar-professor", definir_ativo, "volta a permitir o login"),
        ("listar-professores", listar, "mostra as contas existentes"),
        ("limpar", limpar, "aplica já a retenção (a API também faz isso sozinha a cada 6 horas)"),
    ]:
        comando = comandos.add_parser(nome, help=ajuda)
        comando.set_defaults(funcao=funcao)
        if nome not in ("listar-professores", "limpar"):
            comando.add_argument("--email", required=True, type=lambda e: e.strip().lower())
        if nome == "criar-professor":
            comando.add_argument("--nome", required=True)
    args = leitor.parse_args()
    with nova_sessao() as db:
        args.funcao(db, args)
        db.commit()


if __name__ == "__main__":
    main()
