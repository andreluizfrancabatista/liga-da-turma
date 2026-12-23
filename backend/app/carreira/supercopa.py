"""Supercopa: o mata-mata entre os aprovados da turma, sorteado uma vez, na homologação do semestre.

Cada confronto tem um vencedor sorteado com P(A) = XP_A^k / (XP_A^k + XP_B^k). Com k = 1 a chance é proporcional ao
XP; com k = 3 quem tem mais XP quase sempre passa. Quem tem mais XP fica do lado que recebe a folga (bye) quando o
número de aprovados não é potência de 2. Com um aprovado só, ele é campeão sem jogar; sem aprovados, não há Supercopa.

O resultado fica guardado na liga (configuracoes["supercopa"]): o telão e as telas só mostram o que já foi sorteado.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.carreira import faixas
from app.carreira import missoes as missoes_carreira
from app.modelos import Liga, Universo
from app.seguranca import agora
from app.simulacao.sementes import derivar, gerador

K_PADRAO = 2
CHANCE_PENALTIS = 0.18  # empates no tempo normal, decididos nos pênaltis


def chance(xp_a: float, xp_b: float, k: float = K_PADRAO) -> float:
    """Probabilidade de A passar."""
    a, b = max(xp_a, 0.0) ** k, max(xp_b, 0.0) ** k
    return 0.5 if a + b == 0 else a / (a + b)


def ordem_das_sementes(tamanho: int) -> list[int]:
    """Posições na chave (1 é a melhor semente): 1 x 8, 4 x 5, 2 x 7, 3 x 6 numa chave de 8."""
    ordem = [1]
    while len(ordem) < tamanho:
        n = 2 * len(ordem)
        ordem = [x for s in ordem for x in (s, n + 1 - s)]
    return ordem


def nome_da_fase(confrontos: int) -> str:
    return {1: "final", 2: "semifinal", 4: "quartas", 8: "oitavas"}.get(confrontos, "primeira_fase")


def _placar(rng, vence_a: bool) -> dict:
    if rng.random() < CHANCE_PENALTIS:
        gols = int(rng.integers(0, 3))
        vencedor = int(rng.integers(3, 6))
        perdedor = vencedor - int(rng.integers(1, 3))
        pa, pb = (vencedor, perdedor) if vence_a else (perdedor, vencedor)
        return {"gols_a": gols, "gols_b": gols, "penaltis_a": pa, "penaltis_b": pb}
    vencedor = 1 + int(rng.poisson(0.9))
    perdedor = int(rng.integers(0, vencedor))
    ga, gb = (vencedor, perdedor) if vence_a else (perdedor, vencedor)
    return {"gols_a": ga, "gols_b": gb, "penaltis_a": None, "penaltis_b": None}


def sortear(participantes: list[dict], k: float, semente: str) -> dict:
    """participantes: dicionários com "aluno_id" e "xp". Devolve as fases e o campeão (aluno_id)."""
    rng = gerador(semente)
    ordenados = sorted(participantes, key=lambda p: (-p["xp"], p["aluno_id"]))
    if len(ordenados) <= 1:
        return {"fases": [], "campeao": ordenados[0]["aluno_id"] if ordenados else None}
    tamanho = 1
    while tamanho < len(ordenados):
        tamanho *= 2
    # Sementes que passam do número de aprovados viram folga: o adversário de uma semente alta é quem sobra
    chave = [ordenados[s - 1] if s <= len(ordenados) else None for s in ordem_das_sementes(tamanho)]
    fases = []
    while len(chave) > 1:
        confrontos, proxima = [], []
        for a, b in zip(chave[::2], chave[1::2], strict=True):
            if b is None or a is None:
                passa = a or b
                confrontos.append({"a": passa["aluno_id"], "b": None, "vencedor": passa["aluno_id"], "folga": True})
                proxima.append(passa)
                continue
            p = chance(a["xp"], b["xp"], k)
            vence_a = bool(rng.random() < p)
            confrontos.append(
                {"a": a["aluno_id"], "b": b["aluno_id"], "chance_a": round(p, 4), "folga": False,
                 "vencedor": (a if vence_a else b)["aluno_id"], **_placar(rng, vence_a)}
            )  # fmt: skip
            proxima.append(a if vence_a else b)
        fases.append({"nome": nome_da_fase(len(confrontos)), "confrontos": confrontos})
        chave = proxima
    return {"fases": fases, "campeao": chave[0]["aluno_id"]}


def nota_final(db: Session, universo: Universo) -> float:
    """A nota do semestre, de 0 a 100: o XP de todas as missões liberadas (o que não veio conta zero)."""
    from app.carreira import universo as universos

    rodadas = [r.id for r in missoes_carreira.liberadas(db, universo.liga_id)]
    return round(universos.xp_das_missoes(db, universo.aluno, rodadas)[0], 1)


def gerar(db: Session, liga: Liga) -> dict:
    """Sorteia a Supercopa e guarda na liga. Chamado uma vez, na homologação."""
    k = float((liga.configuracoes or {}).get("supercopa_k", K_PADRAO))
    participantes = [p for p in _participantes(db, liga) if faixas.aprovado(p["xp"])]
    resultado = sortear(participantes, k, derivar(liga.segredo, "supercopa"))
    supercopa = {"k": k, "sorteada_em": agora().isoformat(), "participantes": participantes, **resultado}
    liga.configuracoes = {**(liga.configuracoes or {}), "supercopa": supercopa}
    return supercopa


def da_liga(liga: Liga) -> dict | None:
    return (liga.configuracoes or {}).get("supercopa")


def _participantes(db: Session, liga: Liga) -> list[dict]:
    lista = []
    for u in db.scalars(select(Universo).where(Universo.liga_id == liga.id).order_by(Universo.id)):
        nota = nota_final(db, u)
        c = u.aluno.clube
        lista.append(
            {"aluno_id": u.aluno_id, "aluno": u.aluno.nome, "clube": c.nome, "estado": u.estado, "xp": nota,
             "cor_primaria": c.cor_primaria, "cor_secundaria": c.cor_secundaria, "escudo": c.escudo}
        )  # fmt: skip
    return lista


def para_o_professor(db: Session, liga: Liga) -> dict:
    """Depois da homologação, o sorteio; antes, a prévia com a nota de agora de cada aluno."""
    k = float((liga.configuracoes or {}).get("supercopa_k", K_PADRAO))
    if sorteio := da_liga(liga):
        return {"sorteada": True, "k": sorteio["k"], **sorteio}
    previa = sorted(_participantes(db, liga), key=lambda p: (-p["xp"], p["aluno"]))
    return {"sorteada": False, "k": k, "previa": [p | {"aprovado": faixas.aprovado(p["xp"])} for p in previa]}


def para_o_aluno(liga: Liga, aluno_id: int) -> dict:
    """Sem as notas dos colegas nem as chances: só quem jogou, os placares e o campeão."""
    sorteio = da_liga(liga)
    if sorteio is None:
        return {"sorteada": False}
    ocultas = {"xp", "aluno_id"}
    ids = {p["aluno_id"]: i for i, p in enumerate(sorteio["participantes"])}

    def quem(aluno_id):
        return None if aluno_id is None else ids[aluno_id]

    fases = [
        {
            "nome": f["nome"],
            "confrontos": [
                {k: v for k, v in c.items() if k not in ("chance_a", "a", "b", "vencedor")}
                | {"a": quem(c["a"]), "b": quem(c["b"]), "vencedor": quem(c["vencedor"])}
                for c in f["confrontos"]
            ],
        }
        for f in sorteio["fases"]
    ]
    return {
        "sorteada": True,
        "participantes": [
            {k: v for k, v in p.items() if k not in ocultas} | {"voce": p["aluno_id"] == aluno_id}
            for p in sorteio["participantes"]
        ],
        "fases": fases,
        "campeao": quem(sorteio["campeao"]),
        "classificado": aluno_id in ids,
    }
