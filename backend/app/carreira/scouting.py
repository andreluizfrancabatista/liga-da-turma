"""Scouting pelo Colab: a base que o aluno baixa, conforme o nível do departamento, e os relatórios.

O servidor nunca roda código do aluno. O aluno analisa a base no Colab e envia um relatório com os
alvos e a justificativa. Isso destrava as contratações acima de R$ 500 mil (nenhuma contratação
importante sem análise de dados) e rende o bônus de constância: R$ 100 mil por missão entregue com
relatório de scouting enviado desde a missão anterior.
"""

import io

import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.carreira import economia, mercado
from app.erros import ErroApi
from app.modelos import Liga, MissaoCarreira, Pacote, RelatorioScouting, Tarefa, Universo
from app.seguranca import agora
from app.simulacao.sementes import derivar, gerador

BONUS_CONSTANCIA = 100_000
MAXIMO_ALVOS = 10
TEXTO_MINIMO = 30
# Ruído multiplicativo nas estatísticas da base, por nível (a sequência de relatórios melhora um nível)
RUIDO = {1: 0.25, 2: 0.18, 3: 0.12, 4: 0.06, 5: 0.0}
SEQUENCIA_PARA_MELHORAR = 3
CADASTRO = ["id", "nome", "posicao", "idade", "reputacao", "valor", "salario"]
FISICO = ["altura_cm", "peso_kg", "pe"]
CONTAGENS_BASICAS = ["jogos", "minutos", "gols", "assistencias"]
CONTAGENS_COMPLETAS = ["passes", "passes_certos", "desarmes"]


def sequencia(db: Session, universo: Universo) -> int:
    """Quantas missões seguidas, da mais recente para trás, tiveram relatório de scouting antes da entrega."""
    missoes = db.scalars(
        select(MissaoCarreira).where(MissaoCarreira.universo_id == universo.id).order_by(MissaoCarreira.ordem)
    ).all()
    consulta = select(RelatorioScouting.enviado_em).where(RelatorioScouting.universo_id == universo.id)
    envios = list(db.scalars(consulta))
    contagem, anterior = 0, None
    seguidas = []
    for m in missoes:
        teve = any((anterior is None or e > anterior) and e <= m.entregue_em for e in envios)
        contagem = contagem + 1 if teve else 0
        seguidas.append(contagem)
        anterior = m.entregue_em
    return seguidas[-1] if seguidas else 0


def nivel_efetivo(db: Session, universo: Universo) -> int:
    nivel = economia.nivel(universo, "scouting")
    if sequencia(db, universo) >= SEQUENCIA_PARA_MELHORAR:
        nivel = min(economia.NIVEL_MAXIMO, nivel + 1)
    return nivel


def _ruido(liga: Liga, universo: Universo, nivel: int, tamanho: int) -> np.ndarray:
    rng = gerador(derivar(liga.segredo, "carreira", "scouting", universo.id, nivel))
    return np.clip(rng.normal(1, RUIDO[nivel], tamanho), 0.4, 1.6)


def tabelas(db: Session, liga: Liga, universo: Universo) -> dict[str, pd.DataFrame]:
    """`mercado` (um jogador por linha) e `temporadas` (um jogador por temporada), conforme o nível."""
    nivel = nivel_efetivo(db, universo)
    base = mercado.base(liga)
    cadastro = pd.DataFrame([a.publico() for a in base])
    colunas = CADASTRO + (FISICO if nivel >= 3 else [])
    tabela_mercado = cadastro[colunas].copy()

    linhas = []
    for a in base:
        historico = a.historico if nivel >= 2 else a.historico[-1:]
        for h in historico:
            linhas.append({"id": a.jogador.id, **h})
    temporadas = pd.DataFrame(linhas)
    contagens = CONTAGENS_BASICAS + (CONTAGENS_COMPLETAS if nivel >= 2 else [])
    if nivel >= 3:
        contagens = contagens + ["lesoes"]
    temporadas = temporadas[["id", "temporada", *contagens]].copy()
    if RUIDO[nivel]:
        fator = _ruido(liga, universo, nivel, len(temporadas))
        for coluna in [c for c in contagens if c not in ("jogos", "minutos", "lesoes")]:
            temporadas[coluna] = (temporadas[coluna] * fator).round().astype(int)
        if "passes_certos" in temporadas:
            temporadas["passes_certos"] = np.minimum(temporadas["passes_certos"], temporadas["passes"])
    if nivel >= 5:
        # Nível máximo: o olheiro também dá uma estimativa do potencial (com pouco erro)
        rng = gerador(derivar(liga.segredo, "carreira", "potencial", universo.id))
        tabela_mercado["potencial_estimado"] = [int(a.potencial + rng.normal(0, 2)) for a in base]
    return {"mercado": tabela_mercado, "temporadas": temporadas}


def csv(tabela: pd.DataFrame) -> bytes:
    saida = io.StringIO()
    tabela.to_csv(saida, index=False)
    return saida.getvalue().encode()


def enviar(db: Session, liga: Liga, universo: Universo, alvos: list[int], texto: str) -> RelatorioScouting:
    alvos = list(dict.fromkeys(int(a) for a in alvos))
    if not 1 <= len(alvos) <= MAXIMO_ALVOS or any(not 1 <= a <= len(mercado.base(liga)) for a in alvos):
        raise ErroApi("alvos_invalidos", maximo=MAXIMO_ALVOS)
    texto = " ".join(texto.split())
    if len(texto) < TEXTO_MINIMO:
        raise ErroApi("relatorio_curto")
    relatorio = RelatorioScouting(universo_id=universo.id, alvos=alvos, texto=texto[:4000])
    db.add(relatorio)
    # A tarefa "primeiro relatório de scouting" da missão 1 se completa sozinha
    consulta = (
        select(Tarefa)
        .join(Pacote, Pacote.id == Tarefa.pacote_id)
        .where(Pacote.aluno_id == universo.aluno_id, Tarefa.tipo == "scouting", Tarefa.tentativas == 0)
    )
    for tarefa in db.scalars(consulta):
        tarefa.tentativas, tarefa.melhor_fracao = 1, 1.0
        tarefa.concluida_em = agora()
    db.flush()
    return relatorio


def pagar_constancia(db: Session, universo: Universo, missao: MissaoCarreira) -> None:
    """Chamado quando a missão entra na fila: paga se houve relatório desde a missão anterior."""
    anterior = db.scalar(
        select(MissaoCarreira.entregue_em).where(
            MissaoCarreira.universo_id == universo.id, MissaoCarreira.ordem == missao.ordem - 1
        )
    )
    consulta = select(RelatorioScouting.id).where(RelatorioScouting.universo_id == universo.id)
    if anterior is not None:
        consulta = consulta.where(RelatorioScouting.enviado_em > anterior)
    if db.scalar(consulta.limit(1)):
        texto = f"Constância do scouting, missão {missao.ordem}"
        economia.lancar(db, universo, "constancia", BONUS_CONSTANCIA, texto, missao.id)


def listar(db: Session, liga: Liga, universo: Universo) -> list[dict]:
    base = mercado.base(liga)
    consulta = (
        select(RelatorioScouting)
        .where(RelatorioScouting.universo_id == universo.id)
        .order_by(RelatorioScouting.id.desc())
    )
    return [
        {
            "id": r.id,
            "enviado_em": r.enviado_em.isoformat(),
            "texto": r.texto,
            "alvos": [
                {"id": a, "nome": base[a - 1].jogador.nome, "posicao": base[a - 1].jogador.posicao} for a in r.alvos
            ],
        }
        for r in db.scalars(consulta)
    ]
