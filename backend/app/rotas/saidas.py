from app import esquemas as s
from app.modelos import Aluno, Clube, Liga
from app.servicos import ligas


def clube(c: Clube) -> s.ClubeSaida:
    return s.ClubeSaida(
        id=c.id, nome=c.nome, cor_primaria=c.cor_primaria, cor_secundaria=c.cor_secundaria, bot=c.aluno is None
    )


def _resumo(liga: Liga) -> dict:
    return {
        "id": liga.id,
        "nome": liga.nome,
        "codigo": liga.codigo,
        "status": liga.status,
        "criada_em": liga.criada_em,
        "total_clubes": len(liga.clubes),
        "total_alunos": len(ligas.alunos(liga)),
    }


def liga_resumo(liga: Liga) -> s.LigaResumo:
    return s.LigaResumo(**_resumo(liga))


def liga_detalhe(liga: Liga) -> s.LigaDetalhe:
    return s.LigaDetalhe(
        **_resumo(liga),
        configuracoes=s.ConfiguracoesLiga(**liga.configuracoes),
        alunos=[
            s.AlunoNoPainel(
                id=a.id, nome=a.nome, clube=clube(a.clube), entrou_em=a.entrou_em, ultimo_acesso_em=a.ultimo_acesso_em
            )
            for a in sorted(ligas.alunos(liga), key=lambda a: a.nome.casefold())
        ],
        bots=[clube(c) for c in ligas.bots(liga)],
    )


def estado_aluno(aluno: Aluno) -> s.EstadoAluno:
    liga = aluno.clube.liga
    return s.EstadoAluno(
        nome=aluno.nome,
        clube=clube(aluno.clube),
        liga=s.LigaDoAluno(nome=liga.nome, codigo=liga.codigo, status=liga.status),
        clubes=sorted((clube(c) for c in liga.clubes), key=lambda c: c.nome.casefold()),
    )
