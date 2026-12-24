"""O que o aluno faz numa missão: pacote de dados e tarefas, entregas e relatório. Sem commit."""

import gzip
import io
import threading
from collections import Counter

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session, undefer

from app.carreira import contexto as contexto_carreira
from app.carreira import missoes as missoes_carreira
from app.carreira import universo as universo_carreira
from app.erros import ErroApi
from app.modelos import (
    Aluno,
    Entrega,
    Liga,
    Pacote,
    Relatorio,
    Rodada,
    TabelaPacote,
    Tarefa,
)
from app.modulos import Modulo, carregar, disponivel
from app.modulos.base import Dados, Indefinida
from app.seguranca import agora
from app.servicos import correcao, ligas
from app.simulacao.sementes import derivar, gerador

MINIMO_RELATORIO = 30


# ------------------------------------------------------------ missão
def rodada_do_aluno(db: Session, aluno: Aluno, missao: int | None = None, *, travar: bool = False) -> Rodada:
    """A missão pedida (ou a primeira pendente). Sem estado escolhido, o aluno ainda não tem missões."""
    if universo_carreira.buscar(db, aluno) is None:
        raise ErroApi("sem_universo")
    rodada = missoes_carreira.buscar(db, aluno, missao, travar=travar)
    if rodada.numero == missoes_carreira.FESTA:
        raise ErroApi("missao_no_jogo")
    return rodada


# ------------------------------------------------------------ pacote
def buscar_pacote(db: Session, aluno: Aluno, rodada: Rodada) -> Pacote | None:
    return db.scalar(select(Pacote).where(Pacote.aluno_id == aluno.id, Pacote.rodada_id == rodada.id))


# Um pacote por vez em cada processo da API. Quando a turma toda abre a rodada junta, gerar em fila é mais rápido
# que gerar tudo ao mesmo tempo (as threads disputariam a CPU) e os primeiros da fila recebem logo o seu.
_FILA = threading.Lock()


def obter_pacote(db: Session, aluno: Aluno, rodada: Rodada) -> Pacote:
    """Cria o pacote no primeiro acesso. Faz commit, porque o site e o Colab podem pedir ao mesmo tempo."""
    if pacote := buscar_pacote(db, aluno, rodada):
        return pacote
    if not disponivel(rodada.modulo):
        raise ErroApi("modulo_indisponivel")
    # Devolve a conexão ao pool enquanto espera a vez, para não prender o banco das outras rotas
    db.rollback()
    with _FILA:
        return _criar_pacote(db, aluno, rodada)


def _criar_pacote(db: Session, aluno: Aluno, rodada: Rodada) -> Pacote:
    db.execute(select(Aluno.id).where(Aluno.id == aluno.id).with_for_update())
    if pacote := buscar_pacote(db, aluno, rodada):
        db.commit()
        return pacote
    pacote = _gerar_pacote(db, ligas.carregar(db, aluno.clube.liga_id), aluno, rodada)
    db.commit()
    return pacote


def _csv(tabela: pd.DataFrame) -> str:
    return tabela.to_csv(index=False)


def _como_o_aluno_le(dados: Dados) -> Dados:
    """O gabarito é calculado sobre a tabela lida do CSV, exatamente como ela chega ao Colab."""
    return Dados({n: pd.read_csv(io.StringIO(_csv(t))) for n, t in dados.tabelas.items()}, dados.oculto)


def _usadas(db: Session, aluno: Aluno) -> Counter:
    consulta = (
        select(Tarefa.modulo, Tarefa.variacao, func.count())
        .join(Pacote)
        .where(Pacote.aluno_id == aluno.id)
        .group_by(Tarefa.modulo, Tarefa.variacao)
    )
    return Counter({(m, v): n for m, v, n in db.execute(consulta)})


def _sortear_variacao(modulo: Modulo, opcoes: list[str], dados: Dados, usadas: Counter, rng):
    """Prefere as que o aluno ainda não viu. Pula as que não têm resposta única com estes dados."""
    sorteio = {v: rng.random() for v in opcoes}
    for variacao in sorted(opcoes, key=lambda v: (usadas[(modulo.id, v)], sorteio[v])):
        try:
            return variacao, getattr(modulo.gerador, variacao)(dados, rng)
        except Indefinida:
            continue
    raise RuntimeError(f"nenhuma variação de {modulo.id} serve para estes dados")


def _montar_tarefa(modulo: Modulo, codigo: str, variacao: str, gabarito) -> Tarefa:
    v = modulo.variacoes[variacao]
    enunciado = v["enunciado"].format_map(gabarito.textos)
    for nome in modulo.tabelas:
        enunciado = enunciado.replace(f"[[{nome}]]", nome)
    return Tarefa(
        codigo=codigo,
        modulo=modulo.id,
        variacao=variacao,
        tipo=v["tipo"],
        titulo=v["titulo"],
        enunciado=enunciado,
        dicas=v["dicas"],
        correcao=v.get("correcao", {}),
        gabarito=correcao.serializar(v["tipo"], gabarito),
    )


def _gerar_pacote(db: Session, liga: Liga, aluno: Aluno, rodada: Rodada) -> Pacote:
    clube = next(c for c in liga.clubes if c.id == aluno.clube_id)

    def rng(*partes):
        return gerador(derivar(liga.segredo, "pacote", rodada.id, clube.id, aluno.id, *partes))

    usadas = _usadas(db, aluno)
    modulo = carregar(rodada.modulo)
    dados = _como_o_aluno_le(modulo.gerador.gerar(contexto_carreira.montar(liga, rng("dados"))))
    sorteio = rng("variacoes")
    tarefas = []
    for codigo in modulo.tarefas:
        variacao, gabarito = _sortear_variacao(modulo, modulo.da_tarefa(codigo), dados, usadas, sorteio)
        tarefa = _montar_tarefa(modulo, codigo, variacao, gabarito)
        tarefa.xp_maximo = missoes_carreira.xp_da_tarefa(rodada.numero, codigo)
        tarefas.append(tarefa)
        usadas[(modulo.id, variacao)] += 1
    tabelas = {n: (t, modulo.tabelas[n]) for n, t in dados.tabelas.items()}

    for ordem, tarefa in enumerate(tarefas):
        tarefa.ordem = ordem
    pacote = Pacote(rodada_id=rodada.id, aluno_id=aluno.id, tarefas=tarefas)
    db.add(pacote)
    db.flush()
    for nome, (tabela, descricao) in tabelas.items():
        csv_gz = gzip.compress(_csv(tabela).encode(), mtime=0)
        publica = {"descricao": descricao["descricao"], "colunas": descricao["colunas"]}
        db.add(TabelaPacote(pacote_id=pacote.id, nome=nome, descricao=publica, csv_gz=csv_gz))
    return pacote


# ------------------------------------------------------------ entregas
def buscar_tarefa(db: Session, pacote: Pacote, codigo: str, *, travar: bool = False) -> Tarefa:
    consulta = select(Tarefa).where(Tarefa.pacote_id == pacote.id, Tarefa.codigo == codigo.strip().lower())
    if travar:
        consulta = (
            consulta.with_for_update().options(undefer(Tarefa.gabarito)).execution_options(populate_existing=True)
        )
    tarefa = db.scalar(consulta)
    if tarefa is None:
        raise ErroApi("nao_encontrado")
    return tarefa


def entregar(db: Session, pacote: Pacote, codigo: str, resposta) -> tuple[Tarefa, correcao.Correcao]:
    tarefa = buscar_tarefa(db, pacote, codigo, travar=True)
    if tarefa.tipo == "scouting":
        raise ErroApi("tarefa_de_scouting")
    resultado = correcao.corrigir(tarefa.tipo, tarefa.gabarito, tarefa.correcao, resposta)
    fracao = resultado.fracao
    db.add(Entrega(tarefa_id=tarefa.id, resposta=resposta, fracao=fracao, mensagem=resultado.mensagem))
    tarefa.tentativas += 1
    tarefa.melhor_fracao = max(tarefa.melhor_fracao, fracao)  # vale a melhor: errar depois não tira nada
    if resultado.correta and tarefa.concluida_em is None:
        tarefa.concluida_em = agora()
    return tarefa, resultado


def proxima_dica(db: Session, pacote: Pacote, codigo: str) -> tuple[str | None, Tarefa]:
    """Uma dica por vez. O uso fica registrado, mas não desconta nada."""
    tarefa = buscar_tarefa(db, pacote, codigo, travar=True)
    if tarefa.dicas_vistas >= len(tarefa.dicas):
        return None, tarefa
    tarefa.dicas_vistas += 1
    return tarefa.dicas[tarefa.dicas_vistas - 1], tarefa


# ------------------------------------------------------------ relatório
def buscar_relatorio(db: Session, aluno_id: int, rodada_id: int) -> Relatorio | None:
    return db.scalar(select(Relatorio).where(Relatorio.aluno_id == aluno_id, Relatorio.rodada_id == rodada_id))


def escrever_relatorio(db: Session, aluno: Aluno, rodada: Rodada, texto: str) -> Relatorio:
    if len(texto) < MINIMO_RELATORIO:
        raise ErroApi("relatorio_curto", minimo=MINIMO_RELATORIO)
    relatorio = buscar_relatorio(db, aluno.id, rodada.id)
    if relatorio is None:
        relatorio = Relatorio(aluno_id=aluno.id, rodada_id=rodada.id, texto=texto, comentario="", tem_imagem=False)
        db.add(relatorio)
    elif relatorio.texto != texto:
        # O professor avaliou outro texto: volta para a fila de correção
        relatorio.texto, relatorio.nota, relatorio.corrigido_em = texto, None, None
        relatorio.enviado_em = agora()
    return relatorio


def trocar_imagem(db: Session, aluno: Aluno, rodada: Rodada, imagem: bytes | None) -> Relatorio:
    relatorio = buscar_relatorio(db, aluno.id, rodada.id)
    if relatorio is None:
        raise ErroApi("sem_relatorio")
    relatorio.imagem, relatorio.tem_imagem = imagem, imagem is not None
    relatorio.nota, relatorio.corrigido_em = None, None
    return relatorio
