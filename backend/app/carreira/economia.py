"""Caixa, departamentos e o que acontece com o elenco a cada rodada (salários, evolução, lesões, base).

O dinheiro é previsível: a entrega da missão paga R$ 600 mil, a qualidade até R$ 400 mil (proporcional ao
XP da missão, acertada sempre que o XP sobe) e a entrega atrasada paga metade. Dinheiro nunca vira XP.
"""

import numpy as np
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.carreira import jogadores
from app.carreira.forca import nota
from app.erros import ErroApi
from app.modelos import Jogador, LancamentoCarreira, MissaoCarreira, Universo
from app.simulacao import elenco

CAIXA_INICIAL = 300_000
PAGAMENTO_ENTREGA = 600_000
PAGAMENTO_QUALIDADE = 400_000
FATOR_ATRASO = 0.5
DEPARTAMENTOS = ("treinamento", "medico", "analise", "scouting", "base", "estadio")
NOMES = {
    "treinamento": "Centro de treinamento",
    "medico": "Departamento médico",
    "analise": "Análise de desempenho",
    "scouting": "Scouting",
    "base": "Academia de base",
    "estadio": "Estádio",
}
NIVEL_MAXIMO = 5
CUSTO_NIVEL = {2: 300_000, 3: 800_000, 4: 1_500_000, 5: 2_500_000}
BILHETERIA = {1: 60_000, 2: 110_000, 3: 180_000, 4: 270_000, 5: 380_000}
BONUS_ANALISE = {1: 0.0, 2: 0.5, 3: 1.0, 4: 1.5, 5: 2.0}  # pontos de força nos jogos
EVOLUCAO = {1: 0.1, 2: 0.2, 3: 0.3, 4: 0.4, 5: 0.5}  # pontos de nota por rodada, para quem tem até 23 anos
REDUCAO_LESAO = {1: 0, 2: 0, 3: 1, 4: 1, 5: 2}  # rodadas a menos fora por lesão
JOVENS_POR_FASE = {1: 1, 2: 1, 3: 2, 4: 3, 5: 3}
ELENCO_MAXIMO = 30
ELENCO_MINIMO = 16
GOLEIROS_MINIMO = 2


def nivel(universo: Universo, departamento: str) -> int:
    return int((universo.departamentos or {}).get(departamento, 1))


def lancar(db: Session, universo: Universo, tipo: str, valor: int, descricao: str, missao_id: int | None = None):
    universo.caixa = int(universo.caixa or 0) + int(valor)
    db.add(
        LancamentoCarreira(
            universo_id=universo.id, missao_id=missao_id, tipo=tipo, valor=int(valor), descricao=descricao[:120]
        )
    )


def extrato(db: Session, universo: Universo, limite: int = 60) -> list[dict]:
    consulta = (
        select(LancamentoCarreira)
        .where(LancamentoCarreira.universo_id == universo.id)
        .order_by(LancamentoCarreira.id.desc())
        .limit(limite)
    )
    return [
        {"tipo": x.tipo, "valor": x.valor, "descricao": x.descricao, "criado_em": x.criado_em.isoformat()}
        for x in db.scalars(consulta)
    ]


# ------------------------------------------------------------ missões
def pagar_entrega(db: Session, universo: Universo, missao: MissaoCarreira) -> None:
    fator = FATOR_ATRASO if missao.atrasada else 1.0
    descricao = f"Missão {missao.ordem} entregue" + (" com atraso" if missao.atrasada else "")
    lancar(db, universo, "entrega", round(PAGAMENTO_ENTREGA * fator), descricao, missao.id)


def acertar_qualidade(db: Session, universo: Universo, xp_da_missao) -> None:
    """Paga a diferença quando o XP de uma missão sobe (reenvio melhor, relatório corrigido). Nunca cobra de volta.

    `xp_da_missao(rodada_id)` devolve (obtido, máximo).
    """
    missoes = db.scalars(select(MissaoCarreira).where(MissaoCarreira.universo_id == universo.id)).all()
    pagos = dict(
        db.execute(
            select(LancamentoCarreira.missao_id, func.sum(LancamentoCarreira.valor))
            .where(LancamentoCarreira.universo_id == universo.id, LancamentoCarreira.tipo == "qualidade")
            .group_by(LancamentoCarreira.missao_id)
        ).all()
    )
    for missao in missoes:
        obtido, maximo = xp_da_missao(missao.rodada_id)
        fracao = obtido / maximo if maximo else 0.0
        devido = round(PAGAMENTO_QUALIDADE * fracao * (FATOR_ATRASO if missao.atrasada else 1.0), -3)
        diferenca = devido - int(pagos.get(missao.id) or 0)
        if diferenca > 0:
            lancar(db, universo, "qualidade", diferenca, f"Qualidade da missão {missao.ordem}", missao.id)


# ------------------------------------------------------------ departamentos
def melhorar(db: Session, universo: Universo, departamento: str) -> None:
    if departamento not in DEPARTAMENTOS:
        raise ErroApi("nao_encontrado")
    atual = nivel(universo, departamento)
    if atual >= NIVEL_MAXIMO:
        raise ErroApi("nivel_maximo")
    custo = CUSTO_NIVEL[atual + 1]
    if universo.caixa < custo:
        raise ErroApi("caixa_insuficiente")
    universo.departamentos = {**(universo.departamentos or {}), departamento: atual + 1}
    lancar(db, universo, "departamento", -custo, f"{NOMES[departamento]}: nível {atual + 1}")


def desfazer_nivel(db: Session, universo: Universo, departamento: str) -> int:
    """O professor desfaz o último nível de um departamento e devolve o que o aluno pagou por ele.
    O que o nível já rendeu (bilheteria, evolução, jovens) fica com o clube."""
    if departamento not in DEPARTAMENTOS:
        raise ErroApi("nao_encontrado")
    atual = nivel(universo, departamento)
    if atual <= 1:
        raise ErroApi("nivel_minimo")
    devolucao = CUSTO_NIVEL[atual]
    universo.departamentos = {**(universo.departamentos or {}), departamento: atual - 1}
    lancar(
        db,
        universo,
        "ajuste",
        devolucao,
        f"Ajuste do professor: {NOMES[departamento]} volta ao nível {atual - 1}",
    )
    return devolucao


def departamentos(universo: Universo) -> list[dict]:
    return [
        {
            "nome": d,
            "nivel": nivel(universo, d),
            "custo_proximo": CUSTO_NIVEL.get(nivel(universo, d) + 1),
            "devolucao": CUSTO_NIVEL.get(nivel(universo, d)),
        }
        for d in DEPARTAMENTOS
    ]


# ------------------------------------------------------------ elenco
def numero_livre(elenco: list[Jogador]) -> int:
    usados = {j.numero for j in elenco}
    return next(n for n in range(1, 100) if n not in usados)


def registro(clube_id: int, j, *, origem: str, valor: int, salario: int, potencial: int, base_id=None) -> Jogador:
    return Jogador(
        clube_id=clube_id,
        numero=j.numero,
        nome=j.nome,
        posicao=j.posicao,
        idade=j.idade,
        altura_cm=j.altura_cm,
        peso_kg=j.peso_kg,
        pe=j.pe,
        atributos=j.atributos,
        propensao_oculta=j.propensao,
        base_id=base_id,
        origem=origem,
        potencial=potencial,
        valor=valor,
        salario=salario,
    )


def elenco_inicial(rng: np.random.Generator, clube_id: int, forca_alvo: float) -> list[Jogador]:
    saida = []
    for j in jogadores.gerar_elenco(rng, forca_alvo):
        n = nota(j)
        valor = jogadores.preco(n + rng.normal(0, 2))
        potencial = int(min(97, round(n + max(0, 27 - j.idade) * rng.uniform(0.3, 1.2))))
        saida.append(
            registro(
                clube_id,
                j,
                origem="inicial",
                valor=valor,
                salario=round(valor * jogadores.SALARIO, -2),
                potencial=potencial,
            )  # fmt: skip
        )
    return saida


def jovens_da_base(rng: np.random.Generator, universo: Universo, elenco: list[Jogador]) -> list[Jogador]:
    """Revelações da academia no começo de cada fase, se houver vaga no elenco."""
    nivel_base = nivel(universo, "base")
    novos = []
    for _ in range(min(JOVENS_POR_FASE[nivel_base], ELENCO_MAXIMO - len(elenco))):
        posicao = str(rng.choice(list(jogadores.PROPORCAO), p=list(jogadores.PROPORCAO.values())))
        alvo = 38 + 2 * nivel_base + rng.normal(0, 3)
        j = jogadores.gerar_jogador(rng, 0, posicao, alvo - jogadores.NOTA_PERFIL[posicao], jogadores._nomes(rng, 1)[0])
        j.idade = int(rng.integers(17, 19))
        j.numero = numero_livre(elenco + novos)
        valor = jogadores.preco(nota(j))
        novos.append(
            registro(
                universo.aluno.clube_id,
                j,
                origem="base",
                valor=valor,
                salario=round(valor * 0.005, -2),
                potencial=int(min(95, 60 + 5 * nivel_base + rng.normal(0, 4))),
            )  # fmt: skip
        )
    return novos


def evoluir(rng: np.random.Generator, universo: Universo, elenco: list[Jogador]) -> None:
    """Centro de treinamento: quem tem até 23 anos se aproxima do potencial (os outros, pela metade)."""
    ganho = EVOLUCAO[nivel(universo, "treinamento")]
    for r in elenco:
        if r.potencial is None:
            continue
        objeto = jogadores_dataclass(r)
        falta = r.potencial - nota(objeto)
        if falta <= 0:
            continue
        esperado = min(falta, ganho if r.idade <= 23 else ganho / 2)
        # Sobe 1 ponto nos atributos principais com chance proporcional ao ganho esperado
        if rng.random() < esperado:
            atributos = dict(r.atributos)
            for a in jogadores.PRINCIPAIS[r.posicao]:
                atributos[a] = min(97, atributos[a] + 1)
            r.atributos = atributos


def jogadores_dataclass(r: Jogador) -> elenco.Jogador:
    return elenco.Jogador(
        id=r.id, numero=r.numero, nome=r.nome, posicao=r.posicao, idade=r.idade, altura_cm=r.altura_cm,
        peso_kg=r.peso_kg, pe=r.pe, atributos=r.atributos, propensao=r.propensao_oculta, fora_por=r.fora_por,
    )  # fmt: skip


def reduzir_lesao(universo: Universo, rodadas_fora: int) -> int:
    return max(1, rodadas_fora - REDUCAO_LESAO[nivel(universo, "medico")]) if rodadas_fora > 0 else 0


def custos_da_rodada(db: Session, universo: Universo, elenco: list[Jogador], rodada_texto: str) -> None:
    lancar(db, universo, "bilheteria", BILHETERIA[nivel(universo, "estadio")], f"Bilheteria, {rodada_texto}")
    folha = sum(int(j.salario or 0) for j in elenco)
    if folha:
        lancar(db, universo, "salarios", -folha, f"Salários, {rodada_texto}")
