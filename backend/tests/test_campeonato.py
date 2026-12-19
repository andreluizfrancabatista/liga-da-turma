import pytest
from sqlalchemy import func, select, update

from app.modelos import Clube, Jogador, Liga, Partida, Rodada
from app.servicos import campeonato, ligas
from app.simulacao import motor
from tests.conftest import entrar, novo_professor

NOME = "Ciência de Dados 2027/1 - Turma A"


@pytest.fixture
def ativa(prof):
    """Liga pequena já iniciada, com um aluno."""
    liga = prof.post("ligas", json={"nome": NOME, "configuracoes": {"tamanho": 6}}).json()
    aluno, _ = entrar(liga["codigo"])
    prof.post(f"ligas/{liga['id']}/ativar")
    return liga | {"url": f"ligas/{liga['id']}", "aluno": aluno}


def abrir(prof, liga, modulo="limpeza-1", **extras):
    return prof.post(f"{liga['url']}/rodadas", json={"modulo": modulo} | extras)


def jogar(prof, liga, numero, jornadas=1):
    assert abrir(prof, liga, jornadas=jornadas).status_code == 201
    assert prof.post(f"{liga['url']}/rodadas/{numero}/fechar", json={}).status_code == 200
    assert prof.post(f"{liga['url']}/rodadas/{numero}/publicar").status_code == 200


def test_iniciar_cria_elencos_e_temporada_passada(ativa, db):
    assert db.scalar(select(func.count(Jogador.id))) == 6 * 24
    assert sorted(db.scalars(select(Clube.ordem))) == list(range(6))
    por_temporada = db.execute(select(Partida.temporada, func.count()).group_by(Partida.temporada)).all()
    assert por_temporada == [(0, 30 * 3)]
    assert db.scalar(select(func.max(Jogador.fora_por))) == 0
    elenco = ativa["aluno"].get("aluno/elenco").json()
    assert len(elenco) == 24 and elenco[0]["posicao"] == "GOL"
    assert elenco[0]["jogos"] == 0  # a temporada passada não conta nos números da liga


def test_sem_rodada_antes_de_iniciar(prof, liga):
    r = prof.post(f"ligas/{liga['id']}/rodadas", json={"modulo": "limpeza-1"})
    assert r.json()["erro"] == "status_nao_permite"
    aluno, _ = entrar(liga["codigo"])
    assert aluno.get("aluno/rodada").json() == {"rodada": None, "jogos": [], "jornadas_publicadas": 0, "versao": "0/"}


def test_resultados_so_aparecem_para_a_turma_depois_de_publicar(prof, ativa):
    aluno, url = ativa["aluno"], ativa["url"]
    antes = aluno.get("aluno/rodada").json()
    assert (antes["rodada"], antes["jogos"][0]["jornada"]) == (None, 1)

    painel = abrir(prof, ativa, modulo="visualizacao", com_sujeira=True).json()
    assert painel["em_andamento"]["status"] == "aberta"
    visto = aluno.get("aluno/rodada").json()
    assert (visto["rodada"]["modulo"], visto["rodada"]["com_sujeira"]) == ("visualizacao", True)
    adversario = visto["jogos"][0]["adversario"]["id"]

    prof.post(f"{url}/rodadas/1/fechar", json={})
    [jornada] = prof.get(f"{url}/campeonato").json()["jornadas"]
    assert jornada["publicada"] is False and len(jornada["partidas"]) == 3
    partida = jornada["partidas"][0]["id"]
    oculto = aluno.get("aluno/campeonato").json()
    assert oculto["jornadas"] == [] and {i["jogos"] for i in oculto["tabela"]} == {0}
    assert aluno.get(f"aluno/partidas/{partida}").status_code == 404
    assert {j["jogos"] for j in aluno.get("aluno/elenco").json()} == {0}
    assert aluno.get("aluno/rodada").json()["rodada"]["status"] == "fechada"

    prof.post(f"{url}/rodadas/1/publicar")
    aberto = aluno.get("aluno/campeonato").json()
    assert {i["jogos"] for i in aberto["tabela"]} == {1}
    meu = aluno.get("aluno/estado").json()["clube"]["id"]
    jogo = next(p for p in aberto["jornadas"][0]["partidas"] if meu in (p["mandante_id"], p["visitante_id"]))
    assert adversario in (jogo["mandante_id"], jogo["visitante_id"])  # o adversário anunciado foi o enfrentado
    detalhe = aluno.get(f"aluno/partidas/{jogo['id']}").json()
    gols = sum(e.get("resultado") == "gol" for e in detalhe["eventos"])
    assert gols == jogo["gols_mandante"] + jogo["gols_visitante"]
    assert sum(j["jogos"] for j in aluno.get("aluno/elenco").json()) >= 11
    assert "semente" not in detalhe and "forcas" not in detalhe
    assert aluno.get("aluno/rodada").json()["jogos"][0]["jornada"] == 2


def test_fluxo_da_rodada(prof, ativa, monkeypatch):
    from app.servicos import campeonato

    monkeypatch.setattr(campeonato, "disponivel", lambda m: m != "knn")
    url = ativa["url"]
    assert prof.post(f"{url}/rodadas/1/fechar", json={}).json()["erro"] == "sem_rodada"
    assert abrir(prof, ativa, modulo="inexistente").json()["erro"] == "dados_invalidos"
    assert abrir(prof, ativa, modulo="knn").json()["erro"] == "modulo_indisponivel"
    assert abrir(prof, ativa).status_code == 201
    assert abrir(prof, ativa).json()["erro"] == "rodada_pendente"
    assert prof.post(f"{url}/encerrar").json()["erro"] == "rodada_pendente"
    assert prof.post(f"{url}/rodadas/1/publicar").json()["erro"] == "sem_rodada"
    assert prof.delete(f"{url}/rodadas/1").json()["em_andamento"] is None
    assert abrir(prof, ativa).json()["em_andamento"]["numero"] == 1
    assert prof.post(f"{url}/rodadas/1/fechar", json={}).status_code == 200
    assert prof.post(f"{url}/rodadas/1/fechar", json={}).json()["erro"] == "sem_rodada"
    assert prof.delete(f"{url}/rodadas/1").json()["erro"] == "sem_rodada"
    prof.post(f"{url}/rodadas/1/publicar")
    abrir(prof, ativa)
    # Clique repetido numa aba antiga não age sobre a rodada seguinte
    assert prof.post(f"{url}/rodadas/1/fechar", json={}).json()["erro"] == "sem_rodada"


def test_varias_jornadas_e_tabela_coerente(prof, ativa):
    url = ativa["url"]
    jogar(prof, ativa, 1)
    abrir(prof, ativa)
    prof.post(f"{url}/rodadas/2/fechar", json={"jornadas": 3})
    prof.post(f"{url}/rodadas/2/publicar")
    dados = prof.get(f"{url}/campeonato").json()
    assert [(j["numero"], j["rodada"]) for j in dados["jornadas"]] == [(1, 1), (2, 2), (3, 2), (4, 2)]
    tabela = dados["tabela"]
    assert {i["jogos"] for i in tabela} == {4}
    assert all(i["pontos"] == 3 * i["vitorias"] + i["empates"] for i in tabela)
    assert all(i["vitorias"] + i["empates"] + i["derrotas"] == len(i["ultimos"]) == 4 for i in tabela)
    assert sum(i["saldo"] for i in tabela) == 0
    assert tabela == sorted(tabela, key=lambda i: (-i["pontos"], -i["vitorias"], -i["saldo"], -i["gols_pro"]))
    assert [i["posicao"] for i in tabela] == [1, 2, 3, 4, 5, 6]


def test_sugestao_de_modulo_e_so_um_destaque(prof, ativa):
    def sugerido(painel):
        return [m["id"] for m in painel["modulos"] if m["sugerido"]]

    assert sugerido(prof.get(f"{ativa['url']}/rodadas").json()) == ["limpeza-1"]
    assert sugerido(abrir(prof, ativa, modulo="visualizacao").json()) == ["limpeza-1"]  # pulou e continua sugerindo
    prof.delete(f"{ativa['url']}/rodadas/1")
    painel = abrir(prof, ativa, modulo="limpeza-1").json()
    assert sugerido(painel) == ["limpeza-2"]
    assert {m["id"]: m["vezes"] for m in painel["modulos"]}["limpeza-1"] == 1
    assert len(painel["modulos"]) == 13


def test_partidas_podem_ser_refeitas_a_partir_da_semente(prof, ativa, db):
    abrir(prof, ativa)
    liga = ligas.carregar(db, ativa["id"])
    times, _ = campeonato._montar_times(db, liga)  # elencos como estavam antes do fechamento
    prof.post(f"{ativa['url']}/rodadas/1/fechar", json={})
    for p in db.scalars(select(Partida).where(Partida.temporada == 1)):
        refeita = motor.simular(p.semente, times[p.mandante_id], times[p.visitante_id])
        assert refeita.gols == (p.gols_mandante, p.gols_visitante)
        assert refeita.eventos == p.eventos and refeita.estatisticas == p.estatisticas


def test_resetar_apaga_o_campeonato_e_permite_recomecar(prof, ativa, db):
    jogar(prof, ativa, 1)
    prof.post(f"{ativa['url']}/resetar", json={"confirmacao": NOME, "manter_alunos": True})
    for tabela in (Partida, Rodada, Jogador):
        assert db.scalar(select(func.count(tabela.id))) == 0
    assert ativa["aluno"].get("aluno/elenco").json() == []
    assert ativa["aluno"].get("aluno/campeonato").json()["jornadas"] == []
    assert prof.post(f"{ativa['url']}/ativar").json()["status"] == "ativa"
    # A 0004 dá um escudo sorteado a cada clube que já existia
    assert all(a["clube"]["escudo"]["forma"] for a in prof.get(ativa["url"]).json()["alunos"])
    jogar(prof, ativa, 1)


def test_aluno_removido_e_aluno_atrasado_mantem_a_campanha(prof, ativa):
    jogar(prof, ativa, 1)
    aluno_id = prof.get(ativa["url"]).json()["alunos"][0]["id"]
    prof.delete(f"alunos/{aluno_id}")
    assert {i["jogos"] for i in prof.get(f"{ativa['url']}/campeonato").json()["tabela"]} == {1}
    novo, r = entrar(ativa["codigo"], clube="Chegou Depois")
    assert r.status_code == 201
    meu = next(i for i in novo.get("aluno/campeonato").json()["tabela"] if i["clube"]["nome"] == "Chegou Depois")
    assert meu["jogos"] == 1
    assert len(novo.get("aluno/elenco").json()) == 24


def test_encerrar_e_excluir_com_campeonato(prof, ativa, db):
    jogar(prof, ativa, 1)
    assert prof.post(f"{ativa['url']}/encerrar").json()["status"] == "encerrada"
    assert abrir(prof, ativa).json()["erro"] == "status_nao_permite"
    assert ativa["aluno"].get("aluno/rodada").json()["jogos"] == []
    assert prof.request("DELETE", ativa["url"], json={"confirmacao": NOME}).status_code == 204
    assert db.scalar(select(func.count(Partida.id))) == 0


def test_liga_arquivada_nao_muda(prof, ativa):
    abrir(prof, ativa)
    prof.post(f"{ativa['url']}/arquivar")
    assert prof.post(f"{ativa['url']}/rodadas/1/fechar", json={}).json()["erro"] == "sem_rodada"
    prof.post(f"{ativa['url']}/desarquivar")
    assert prof.post(f"{ativa['url']}/rodadas/1/fechar", json={}).status_code == 200


def test_outro_professor_e_outra_liga_nao_alcancam(prof, ativa):
    jogar(prof, ativa, 1)
    partida = prof.get(f"{ativa['url']}/campeonato").json()["jornadas"][0]["partidas"][0]["id"]
    outro = novo_professor("outro@exemplo.com")
    url = ativa["url"]
    respostas = [
        outro.get(f"{url}/rodadas"),
        outro.get(f"{url}/campeonato"),
        outro.get(f"{url}/telao"),
        outro.get(f"{url}/partidas/{partida}"),
        outro.post(f"{url}/rodadas", json={"modulo": "visualizacao"}),
        outro.post(f"{url}/rodadas/1/fechar", json={}),
        outro.post(f"{url}/rodadas/1/publicar"),
        outro.delete(f"{url}/rodadas/1"),
    ]
    assert {r.status_code for r in respostas} == {404}
    liga_do_outro = outro.post("ligas", json={"nome": "Turma Z"}).json()
    de_fora, _ = entrar(liga_do_outro["codigo"])
    assert de_fora.get(f"aluno/partidas/{partida}").status_code == 404


def test_migracao_devolve_ligas_da_etapa_1_a_preparacao(prof, ativa, db):
    """Executa a migração 0002 sobre um banco com uma liga iniciada na versão anterior."""
    import subprocess
    import sys

    from tests.conftest import RAIZ

    def alembic(*args):
        subprocess.run([sys.executable, "-m", "alembic", *args], cwd=RAIZ, check=True, capture_output=True)

    db.execute(update(Liga).values(status="ativa"))
    db.commit()
    db.commit()
    alembic("downgrade", "0001")
    alembic("upgrade", "head")
    assert prof.get(ativa["url"]).json()["status"] == "preparacao"
    assert prof.get(ativa["url"]).json()["total_alunos"] == 1
    assert prof.post(f"{ativa['url']}/ativar").json()["status"] == "ativa"


def test_telao_mostra_o_fechamento_e_a_tabela_antes_e_depois(prof, ativa):
    url = ativa["url"]
    vazio = prof.get(f"{url}/telao").json()
    assert vazio["rodada"] is None and vazio["jornadas"] == [] and not vazio["pode_publicar"]
    jogar(prof, ativa, 1)
    abrir(prof, ativa, jornadas=2)
    assert prof.get(f"{url}/telao").json()["rodada"]["numero"] == 1  # a aberta ainda não tem partidas
    prof.post(f"{url}/rodadas/2/fechar", json={})
    telao = prof.get(f"{url}/telao").json()
    assert telao["rodada"] == {"numero": 2, "modulo": "limpeza-1", "status": "fechada"} and telao["pode_publicar"]
    assert [j["numero"] for j in telao["jornadas"]] == [2, 3]
    assert all(len(j["partidas"]) == 3 for j in telao["jornadas"])
    assert {lin["jogos"] for lin in telao["tabela_antes"]} == {1}
    assert {lin["jogos"] for lin in telao["tabela_depois"]} == {3}
    assert telao["tabela_depois"] == prof.get(f"{url}/campeonato").json()["tabela"]
    for jornada in telao["jornadas"]:
        for p in jornada["partidas"]:
            gols = [lance for lance in p["lances"] if lance["tipo"] == "gol"]
            assert sum(g["lado"] == "mandante" for g in gols) == p["gols_mandante"]
            assert sum(g["lado"] == "visitante" for g in gols) == p["gols_visitante"]
            assert all(g["jogador"] for g in gols)
            assert [lance["minuto"] for lance in p["lances"]] == sorted(lance["minuto"] for lance in p["lances"])
            assert set(p["numeros"]) == {"posse", "finalizacoes", "no_alvo", "xg"}
    # Nome de aluno nunca vai para o telão
    assert "Ana Souza" not in str(telao)
    prof.post(f"{url}/rodadas/2/publicar")
    assert not prof.get(f"{url}/telao").json()["pode_publicar"]
