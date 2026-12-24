"""O que o aluno faz numa rodada: pacote de dados e tarefas, entregas, decisão e relatório. Sem commit."""

import gzip
import io
import threading
from collections import Counter
from dataclasses import asdict

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session, undefer

from app.carreira import contexto as contexto_carreira
from app.carreira import missoes as missoes_carreira
from app.carreira import universo as universo_carreira
from app.erros import ErroApi
from app.modelos import (
    Aluno,
    Decisao,
    Entrega,
    Liga,
    Pacote,
    Relatorio,
    Rodada,
    StatusRodada,
    TabelaPacote,
    Tarefa,
)
from app.modulos import Modulo, carregar, disponivel
from app.modulos.base import Dados, Indefinida, sujar
from app.seguranca import agora
from app.servicos import campeonato, correcao, ligas, xp
from app.simulacao.forca import PIOR_DECISAO
from app.simulacao.sementes import derivar, gerador

AQUECIMENTO = "aq"
MINIMO_RELATORIO = 30
AVISO_SUJEIRA = (
    "\n**Atenção:** nesta rodada os dados vieram com sujeira. Há linhas repetidas, espaços sobrando e maiúsculas "
    "trocadas nos textos, e os números quebrados usam vírgula. Limpe antes de calcular. Na resposta, maiúsculas não "
    "fazem diferença."
)


# ------------------------------------------------------------ rodada
def rodada_aberta(db: Session, liga_id: int, *, travar: bool = False) -> Rodada:
    """Com travar=True, o fechamento da rodada espera esta transação, e ela espera o fechamento."""
    consulta = select(Rodada).where(Rodada.liga_id == liga_id, Rodada.status != StatusRodada.PUBLICADA)
    if travar:
        consulta = consulta.with_for_update(read=True).execution_options(populate_existing=True)
    rodada = db.scalar(consulta)
    if rodada is None or rodada.status is not StatusRodada.ABERTA:
        raise ErroApi("rodada_nao_aberta")
    return rodada


def rodada_do_aluno(db: Session, aluno: Aluno, missao: int | None = None, *, travar: bool = False) -> Rodada:
    """Modo carreira: a missão pedida (ou a primeira pendente). Modo campeonato: a única rodada aberta."""
    if universo_carreira.buscar(db, aluno) is not None:
        rodada = missoes_carreira.buscar(db, aluno, missao, travar=travar)
        if rodada.numero == missoes_carreira.FESTA:
            raise ErroApi("missao_no_jogo")
        return rodada
    return rodada_aberta(db, aluno.clube.liga_id, travar=travar)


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


def _montar_tarefa(modulo: Modulo, codigo: str, variacao: str, gabarito, prefixo: str = "", aviso: str = "") -> Tarefa:
    v = modulo.variacoes[variacao]
    enunciado = v["enunciado"].format_map(gabarito.textos)
    for nome in modulo.tabelas:
        enunciado = enunciado.replace(f"[[{nome}]]", prefixo + nome)
    return Tarefa(
        codigo=codigo,
        modulo=modulo.id,
        variacao=variacao,
        tipo=v["tipo"],
        titulo=v["titulo"],
        enunciado=enunciado + aviso,
        dicas=v["dicas"],
        correcao=v.get("correcao", {}),
        gabarito=correcao.serializar(v["tipo"], gabarito),
        para_decidir=codigo in modulo.decisao["precisa"],
    )


def _curtas(modulo: Modulo) -> list[str]:
    """Variações que cabem no aquecimento: sem previsões e sem as marcadas com revisao: false."""
    return [v for v, d in modulo.variacoes.items() if d["tipo"] != "previsoes" and d.get("revisao", True)]


def _gerar_pacote(db: Session, liga: Liga, aluno: Aluno, rodada: Rodada) -> Pacote:
    clube = next(c for c in liga.clubes if c.id == aluno.clube_id)

    def rng(*partes):
        return gerador(derivar(liga.segredo, "pacote", rodada.id, clube.id, aluno.id, *partes))

    usadas = _usadas(db, aluno)
    modulo = carregar(rodada.modulo)
    carreira = universo_carreira.buscar(db, aluno) is not None
    if carreira:  # modo carreira: dados do estadual do aluno, sem decisão de jogo e sem aquecimento
        contexto = contexto_carreira.montar(db, liga, aluno, rng("dados"))
    else:
        contexto = campeonato.contexto_para_modulo(db, liga, clube, rng("dados"))
    dados = _como_o_aluno_le(modulo.gerador.gerar(contexto))
    campos = [] if carreira else [asdict(c) for c in modulo.gerador.decisao(dados)]
    suja = rodada.com_sujeira and modulo.aceita_sujeira and not modulo.ja_vem_sujo
    sorteio = rng("variacoes")

    tarefas = []
    for codigo in modulo.tarefas:
        variacao, gabarito = _sortear_variacao(modulo, modulo.da_tarefa(codigo), dados, usadas, sorteio)
        tarefa = _montar_tarefa(modulo, codigo, variacao, gabarito, aviso=AVISO_SUJEIRA if suja else "")
        tarefa.xp_maximo = (
            missoes_carreira.xp_da_tarefa(rodada.numero, codigo)
            if carreira
            else xp.por_tarefa(rodada.valor_xp, len(modulo.tarefas))
        )
        tarefas.append(tarefa)
        usadas[(modulo.id, variacao)] += 1
    sujeira = rng("sujeira")
    # Tabelas marcadas como "limpa" (o teste das previsões) não recebem sujeira: as linhas precisam bater
    tabelas = {
        n: (sujar(t, sujeira) if suja and not modulo.tabelas[n].get("limpa") else t, modulo.tabelas[n])
        for n, t in dados.tabelas.items()
    }

    # Revisão de um módulo que a turma já viu, seja qual for a ordem em que o professor os abriu
    vistos = select(Rodada.modulo).where(Rodada.liga_id == liga.id, Rodada.status == StatusRodada.PUBLICADA).distinct()
    # Só módulos com alguma tarefa curta: previsões não servem para uma revisão de 10 minutos
    vistos = [m for m in db.scalars(vistos) if disponivel(m) and _curtas(carregar(m))]
    if (vistos := sorted(vistos)) and not carreira:
        revisado = carregar(vistos[int(sorteio.integers(len(vistos)))])
        contexto = campeonato.contexto_para_modulo(db, liga, clube, rng("aquecimento"))
        dados = _como_o_aluno_le(revisado.gerador.gerar(contexto))
        variacao, gabarito = _sortear_variacao(revisado, _curtas(revisado), dados, usadas, sorteio)
        tarefa = _montar_tarefa(revisado, AQUECIMENTO, variacao, gabarito, prefixo="aq_")
        tarefa.xp_maximo = xp.XP_AQUECIMENTO
        tarefas.insert(0, tarefa)
        for nome in revisado.variacoes[variacao]["tabelas"]:
            tabelas["aq_" + nome] = (dados.tabelas[nome], revisado.tabelas[nome])

    for ordem, tarefa in enumerate(tarefas):
        tarefa.ordem = ordem
    pacote = Pacote(rodada_id=rodada.id, aluno_id=aluno.id, decisao=campos, tarefas=tarefas)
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


# ------------------------------------------------------------ decisão
def faltam_para_decidir(pacote: Pacote) -> list[str]:
    """Basta ter enviado, certo ou errado: quem analisou mal decide com números ruins."""
    return [t.codigo for t in pacote.tarefas if t.para_decidir and t.tentativas == 0]


def respostas_para_decidir(db: Session, pacote: Pacote) -> list[tuple[Tarefa, object]]:
    """A entrega que vale de cada tarefa: a mais recente entre as melhores."""
    saida = []
    for tarefa in (t for t in pacote.tarefas if t.para_decidir and t.tentativas):
        consulta = select(Entrega.resposta).where(Entrega.tarefa_id == tarefa.id)
        ordem = (Entrega.fracao.desc(), Entrega.id.desc())
        saida.append((tarefa, db.scalar(consulta.order_by(*ordem).limit(1))))
    return saida


def avaliar_escolha(campos: list[dict], escolha: dict[str, list[str]]) -> float:
    """Média ponderada dos campos, em que o técnico auxiliar vale 0 e a melhor escolha vale 1."""
    if escolha.keys() != {c["id"] for c in campos}:
        raise ErroApi("escolha_invalida")
    qualidade = 0.0
    for campo in campos:
        opcoes = escolha[campo["id"]]
        if not 1 <= len(opcoes) <= campo["maximo"] or len(set(opcoes)) != len(opcoes):
            raise ErroApi("escolha_invalida")
        if not set(opcoes) <= campo["valores"].keys():
            raise ErroApi("escolha_invalida")
        obtido = sum(campo["valores"][o] for o in opcoes)
        otimo = sum(sorted(campo["valores"].values(), reverse=True)[: campo["maximo"]])
        if otimo > campo["neutro"]:
            qualidade += campo["peso"] * (obtido - campo["neutro"]) / (otimo - campo["neutro"])
    return round(min(1.0, max(PIOR_DECISAO, qualidade / sum(c["peso"] for c in campos))), 4)


def melhor_escolha(campos: list[dict]) -> dict[str, list[str]]:
    """Por campo, os rótulos da melhor escolha, para mostrar depois da rodada."""
    saida = {}
    for c in campos:
        rotulos = dict(c["opcoes"])
        saida[c["id"]] = [rotulos[o] for o in sorted(c["valores"], key=lambda o: -c["valores"][o])[: c["maximo"]]]
    return saida


def conceito(qualidade: float) -> str:
    if qualidade >= 0.85:
        return "otima"
    if qualidade >= 0.35:
        return "boa"
    return "neutra" if qualidade >= -0.1 else "ruim"


def decidir(db: Session, aluno: Aluno, pacote: Pacote, escolha: dict[str, list[str]]) -> Decisao:
    if faltam_para_decidir(pacote):
        raise ErroApi("decisao_bloqueada")
    qualidade = avaliar_escolha(pacote.decisao, escolha)
    decisao = buscar_decisao(db, aluno.id, pacote.rodada_id)
    if decisao is None:
        decisao = Decisao(aluno_id=aluno.id, rodada_id=pacote.rodada_id)
        db.add(decisao)
    decisao.escolha, decisao.qualidade = escolha, qualidade
    return decisao


def buscar_decisao(db: Session, aluno_id: int, rodada_id: int) -> Decisao | None:
    return db.scalar(select(Decisao).where(Decisao.aluno_id == aluno_id, Decisao.rodada_id == rodada_id))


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
