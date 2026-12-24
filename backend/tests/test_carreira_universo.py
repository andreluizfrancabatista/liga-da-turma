"""Modo carreira, etapa 2: universo do aluno, uma entrega = uma rodada, posição pelo XP, esperas."""

import pytest
from sqlalchemy import func, select

from app.carreira import universo as carreira
from app.modelos import ClubeCarreira, FaseCarreira, Jogador, JogoCarreira, Universo
from tests import test_atividades
from tests.test_atividades import TEXTO, Aluno, abrir, fechar_e_publicar, gabarito

# As mesmas fixtures dos testes de atividades (liga com 4 vagas, Ana já dentro e a liga ativa)
liga = test_atividades.liga
ana = test_atividades.ana


@pytest.fixture
def ana_mg(prof, liga, ana):
    assert ana.web.post("aluno/carreira", json={"estado": "mg"}).status_code == 201
    return ana


def carreira_de(aluno) -> dict:
    return aluno.web.get("aluno/carreira").json()["universo"]


def entregar_missao(prof, liga, aluno, db, numero, *, certas=True, relatorio=False, publicar=True):
    """Abre a missão `numero`, envia todas as tarefas e, se pedido, o relatório."""
    abrir(prof, liga)
    codigos = [t["codigo"] for t in aluno.web.get("aluno/atividade").json()["tarefas"]]
    for codigo in codigos:
        aluno.enviar(codigo, gabarito(db, codigo) if certas else "errado")
    if relatorio:
        assert aluno.web.put("aluno/relatorio", json={"texto": TEXTO}).status_code == 200
    if publicar:
        fechar_e_publicar(prof, liga, numero)
    return codigos


def corrigir_todos(prof, liga, nota=3):
    for r in prof.get(f"{liga['url']}/relatorios").json():
        if r["nota"] is None:
            prof.put(f"{liga['url']}/relatorios/{r['id']}", json={"nota": nota, "comentario": "ok"})


# ------------------------------------------------------------ criação
def test_escolher_estado(prof, liga, ana, db):
    inicio = ana.web.get("aluno/carreira").json()
    assert inicio["universo"] is None and len(inicio["estados_livres"]) == 27
    assert ana.web.post("aluno/carreira", json={"estado": "XX"}).json()["erro"] == "estado_invalido"
    u = ana.web.post("aluno/carreira", json={"estado": "mg"}).json()["universo"]
    assert (u["estado"], u["nome_estado"], u["divisao"], u["rodadas_jogadas"]) == ("MG", "Minas Gerais", "C", 0)
    assert len(u["tabela"]) == 8 and sum(not linha["clube"]["bot"] for linha in u["tabela"]) == 1
    assert ana.web.post("aluno/carreira", json={"estado": "SP"}).json()["erro"] == "universo_ja_existe"

    bia = Aluno(liga["codigo"], clube="Raio Verde", nome="Bia Lima")
    assert bia.web.post("aluno/carreira", json={"estado": "MG"}).json()["erro"] == "estado_ocupado"
    livres = bia.web.get("aluno/carreira").json()["estados_livres"]
    assert {"sigla": "BA", "nome": "Bahia"} in livres and all(e["sigla"] != "MG" for e in livres)
    assert bia.web.post("aluno/carreira", json={"estado": "BA"}).status_code == 201

    assert db.scalar(select(func.count(ClubeCarreira.id))) == 42  # 21 clubes do jogo por universo
    nomes = db.scalars(select(ClubeCarreira.nome).where(ClubeCarreira.universo_id == 1)).all()
    assert len(set(nomes)) == 21
    clube_da_ana = db.get(Universo, 1).aluno.clube_id
    assert db.scalar(select(func.count(Jogador.id)).where(Jogador.clube_id == clube_da_ana)) == 18


# ------------------------------------------------------------ uma entrega, uma rodada
def test_sem_entrega_sem_jogos_e_reenvio_nao_gera_rodada(prof, liga, ana_mg, db):
    abrir(prof, liga)
    codigos = [t["codigo"] for t in ana_mg.web.get("aluno/atividade").json()["tarefas"]]
    for codigo in codigos[:-1]:
        ana_mg.enviar(codigo, gabarito(db, codigo))
    assert carreira_de(ana_mg)["rodadas_jogadas"] == 0  # faltou uma tarefa

    ana_mg.enviar(codigos[-1], "errado")
    u = carreira_de(ana_mg)
    assert (u["rodadas_jogadas"], u["missoes_entregues"], u["situacao"]) == (0, 1, "aguardando_relatorio")
    assert ana_mg.web.put("aluno/relatorio", json={"texto": TEXTO}).status_code == 200
    assert carreira_de(ana_mg)["situacao"] == "aguardando_correcao"
    corrigir_todos(prof, liga, nota=2)  # a correção faz a rodada acontecer
    u = carreira_de(ana_mg)
    assert (u["rodadas_jogadas"], u["missoes_entregues"]) == (1, 1)
    assert len(u["jogos"]) == 8 and sum(j["do_aluno"] for j in u["jogos"]) == 2

    ana_mg.enviar(codigos[-1], gabarito(db, codigos[-1]))  # melhora o XP, mas não joga outra rodada
    assert carreira_de(ana_mg)["rodadas_jogadas"] == 1


def test_posicao_segue_o_aproveitamento(prof, liga, ana_mg, db):
    entregar_missao(prof, liga, ana_mg, db, 1)
    u = carreira_de(ana_mg)
    # Tarefas certas, sem relatório: 3 de 4 XP (na primeira missão o relatório vale 1 XP) = 75%, 3º lugar
    assert u["aproveitamento"] == 75 and u["posicao_pelo_xp"] == 3
    assert next(linha["posicao"] for linha in u["tabela"] if not linha["clube"]["bot"]) == 3
    assert all(linha["jogos"] == 2 for linha in u["tabela"])


def test_jogos_do_aluno_tem_o_que_o_telao_mostra(prof, liga, ana_mg, db):
    entregar_missao(prof, liga, ana_mg, db, 1)
    jogos = db.scalars(select(JogoCarreira).join(FaseCarreira).where(FaseCarreira.numero == 1)).all()
    do_aluno = [j for j in jogos if 0 in (j.mandante, j.visitante)]
    assert len(jogos) == 8 and len(do_aluno) == 2
    passada = db.scalars(select(JogoCarreira).join(FaseCarreira).where(FaseCarreira.numero == 0)).all()
    assert len(passada) == 30 and all(j.eventos for j in passada)  # a temporada passada, só como dados
    for j in do_aluno:
        gols = [e for e in j.eventos if e["tipo"] == "finalizacao" and e["resultado"] == "gol"]
        assert len(gols) == j.gols_mandante + j.gols_visitante
    assert all(j.eventos is None for j in jogos if j not in do_aluno)
    detalhe = ana_mg.web.get(f"aluno/carreira/jogos/{do_aluno[0].id}").json()
    assert detalhe["eventos"] and detalhe["mandante"]["nome"] and len(detalhe["jogadores"]) == 36
    outro = next(j for j in jogos if j not in do_aluno)
    assert ana_mg.web.get(f"aluno/carreira/jogos/{outro.id}").json()["erro"] == "nao_encontrado"


# ------------------------------------------------------------ fim de fase e acesso
def test_ultima_rodada_espera_a_correcao_e_o_campeao_sobe(prof, liga, ana_mg, db):
    for numero in range(1, 6):
        entregar_missao(prof, liga, ana_mg, db, numero, relatorio=True)
        if numero < 5:
            corrigir_todos(prof, liga)
    u = carreira_de(ana_mg)
    assert (u["rodadas_jogadas"], u["missoes_entregues"], u["situacao"]) == (4, 5, "aguardando_correcao")

    corrigir_todos(prof, liga)  # a correção destrava a rodada que fecha a fase
    u = carreira_de(ana_mg)
    assert (u["divisao"], u["fase"], u["rodadas_jogadas"]) == ("B", 2, 0)
    assert u["fases"][0] == {"numero": 1, "divisao": "C", "posicao_final": 1, "subiu": True}


def test_quem_nao_alcanca_60_por_cento_repete_a_divisao(prof, liga, ana_mg, db):
    for numero in range(1, 6):
        entregar_missao(prof, liga, ana_mg, db, numero, certas=False)
    u = carreira_de(ana_mg)
    assert u["fases"][0]["posicao_final"] == 8 and u["fases"][0]["subiu"] is False
    assert (u["divisao"], u["fase"]) == ("C", 2)


def test_ultima_missao_espera_a_homologacao(prof, liga, ana_mg, db, monkeypatch):
    monkeypatch.setattr(carreira, "MISSOES", 2)
    entregar_missao(prof, liga, ana_mg, db, 1)
    entregar_missao(prof, liga, ana_mg, db, 2)
    u = carreira_de(ana_mg)
    assert (u["rodadas_jogadas"], u["situacao"]) == (1, "aguardando_homologacao")
    assert prof.post(f"{liga['url']}/homologar").status_code == 200
    u = carreira_de(ana_mg)
    assert (u["rodadas_jogadas"], u["situacao"]) == (2, "pronta")
    painel = prof.get(f"{liga['url']}/carreira").json()
    assert painel[0]["aluno"] == "Ana Souza" and painel[0]["estado"] == "MG"


def test_escolher_estado_antes_de_iniciar_a_liga(prof, liga, db):
    """O elenco do estadual, criado antes do início, não pode impedir a liga de começar."""
    from app.modelos import Aluno as AlunoDb
    from app.modelos import Jogador
    from tests.test_atividades import Aluno

    ana = Aluno(liga["codigo"])
    assert ana.web.post("aluno/carreira", json={"estado": "MG"}).status_code == 201
    bia = Aluno(liga["codigo"], clube="Raio Verde", nome="Bia Lima")
    clube_id = db.scalar(select(AlunoDb.clube_id).where(AlunoDb.nome == "Ana Souza"))
    elenco_antes = db.scalars(select(Jogador.id).where(Jogador.clube_id == clube_id).order_by(Jogador.id)).all()
    r = prof.post(f"{liga['url']}/ativar")
    assert r.status_code == 200 and r.json()["status"] == "ativa", r.text
    db.expire_all()
    assert db.scalars(select(Jogador.id).where(Jogador.clube_id == clube_id).order_by(Jogador.id)).all() == elenco_antes
    assert bia.web.post("aluno/carreira", json={"estado": "SP"}).status_code == 201


def test_nomes_dos_bots_variados():
    import random

    from app.dados import clubes_bots

    for semente in range(20):
        sorteio = random.Random(semente)
        cidades = sorteio.sample(clubes_bots.CIDADES, 21)
        nomes = clubes_bots.nomes_variados(sorteio, cidades)
        formas = [next(f for f in clubes_bots.FORMAS if f.format(c) == n) for n, c in zip(nomes, cidades, strict=True)]
        assert len(set(formas)) == 21 and all(len(n) <= 40 for n in nomes)


def test_niveis_na_escala_da_carreira(prof):
    from tests.test_atividades import Aluno

    liga = prof.post("ligas", json={"nome": "Carreira", "configuracoes": {"modo": "carreira", "tamanho": 28}}).json()
    ana = Aluno(liga["codigo"])
    p = ana.web.get("aluno/progresso").json()
    assert [n["a_partir"] for n in p["niveis"]] == [0, 20, 40, 60, 90]
    assert (p["nivel"]["id"], p["proximo_nivel"]) == ("estagiario", {"id": "analista-junior", "a_partir": 20})
