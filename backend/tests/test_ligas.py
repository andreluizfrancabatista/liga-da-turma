import pytest

from tests.conftest import entrar, novo_professor

NOME = "Ciência de Dados 2027/1 - Turma A"


def ver(prof, liga):
    return prof.get(f"ligas/{liga['id']}").json()


def test_criar_liga_preenche_com_bots_de_nomes_diferentes(liga):
    assert liga["status"] == "preparacao"
    assert len(liga["codigo"]) == 6
    assert len({b["nome"] for b in liga["bots"]}) == 20
    assert "segredo" not in liga


@pytest.mark.parametrize("tamanho", [7, 2, 62])
def test_tamanho_invalido(prof, tamanho):
    r = prof.post("ligas", json={"nome": "Turma B", "configuracoes": {"tamanho": tamanho}})
    assert (r.status_code, r.json()["erro"]) == (422, "dados_invalidos")


def test_maior_liga_possivel(prof):
    r = prof.post("ligas", json={"nome": "Turma B", "configuracoes": {"tamanho": 60}})
    assert len(r.json()["bots"]) == 60


def test_mudar_tamanho_so_na_preparacao_e_sem_expulsar_alunos(prof, liga):
    for i in range(5):
        assert entrar(liga["codigo"], clube=f"Clube Teste {i}")[1].status_code == 201
    url = f"ligas/{liga['id']}"
    r = prof.patch(url, json={"configuracoes": {"tamanho": 4}})
    assert r.json()["erro"] == "tamanho_menor_que_alunos"
    assert len(ver(prof, liga)["bots"]) == 15  # nada mudou
    r = prof.patch(url, json={"configuracoes": {"tamanho": 6, "bots_reserva": 1}}).json()
    assert (r["total_clubes"], r["total_alunos"]) == (6, 5)
    prof.post(f"{url}/ativar")
    assert prof.patch(url, json={"configuracoes": {"tamanho": 8}}).json()["erro"] == "status_nao_permite"
    assert prof.patch(url, json={"nome": "Outro nome"}).json()["nome"] == "Outro nome"


def test_liga_cresce_na_preparacao_e_reserva_bots_ao_ativar(prof):
    liga = prof.post("ligas", json={"nome": "Turma C", "configuracoes": {"tamanho": 4, "bots_reserva": 3}}).json()
    for i in range(5):
        assert entrar(liga["codigo"], clube=f"Clube Teste {i}")[1].status_code == 201
    assert ver(prof, liga)["total_clubes"] == 6
    ativa = prof.post(f"ligas/{liga['id']}/ativar").json()
    assert ativa["total_clubes"] % 2 == 0
    assert len(ativa["bots"]) >= 3


def test_ciclo_de_vida(prof, liga):
    url = f"ligas/{liga['id']}"
    assert prof.post(f"{url}/encerrar").json()["erro"] == "status_nao_permite"
    assert prof.post(f"{url}/ativar").json()["status"] == "ativa"
    assert prof.post(f"{url}/ativar").json()["erro"] == "status_nao_permite"
    assert prof.post(f"{url}/arquivar").json()["status"] == "arquivada"
    assert prof.patch(url, json={"nome": "Novo nome"}).json()["erro"] == "status_nao_permite"
    assert prof.post(f"{url}/desarquivar").json()["status"] == "ativa"
    assert prof.post(f"{url}/encerrar").json()["status"] == "encerrada"


def test_duplicar_copia_configuracoes_sem_alunos(prof):
    liga = prof.post("ligas", json={"nome": "Turma D", "configuracoes": {"tamanho": 8, "bots_reserva": 1}}).json()
    entrar(liga["codigo"])
    nova = prof.post(f"ligas/{liga['id']}/duplicar", json={"nome": "Turma D 2027/2"}).json()
    assert nova["configuracoes"] == liga["configuracoes"]
    assert (nova["total_alunos"], nova["total_clubes"], nova["status"]) == (0, 8, "preparacao")
    assert nova["codigo"] != liga["codigo"]


def test_resetar_mantendo_ou_removendo_alunos(prof, liga):
    aluno, _ = entrar(liga["codigo"])
    url = f"ligas/{liga['id']}"
    prof.post(f"{url}/ativar")
    r = prof.post(f"{url}/resetar", json={"confirmacao": "errado", "manter_alunos": False})
    assert r.json()["erro"] == "confirmacao_incorreta"
    assert ver(prof, liga)["total_alunos"] == 1

    r = prof.post(f"{url}/resetar", json={"confirmacao": NOME, "manter_alunos": True}).json()
    assert (r["status"], r["total_alunos"], r["total_clubes"]) == ("preparacao", 1, 20)
    assert aluno.get("aluno/estado").status_code == 200

    r = prof.post(f"{url}/resetar", json={"confirmacao": NOME, "manter_alunos": False}).json()
    assert (r["total_alunos"], r["total_clubes"]) == (0, 20)
    assert aluno.get("aluno/estado").status_code == 401


def test_excluir_exige_nome_e_apaga_tudo(prof, liga, db):
    from sqlalchemy import func, select

    from app.modelos import Aluno, Clube, Sessao

    entrar(liga["codigo"])
    url = f"ligas/{liga['id']}"
    assert prof.request("DELETE", url, json={"confirmacao": "x"}).json()["erro"] == "confirmacao_incorreta"
    assert prof.request("DELETE", url, json={"confirmacao": NOME}).status_code == 204
    assert prof.get(url).status_code == 404
    assert db.scalar(select(func.count(Clube.id))) == 0
    assert db.scalar(select(func.count(Aluno.id))) == 0
    assert db.scalar(select(func.count(Sessao.id)).where(Sessao.aluno_id.is_not(None))) == 0


def test_codigo_novo_invalida_o_antigo(prof, liga):
    novo = prof.post(f"ligas/{liga['id']}/codigo").json()["codigo"]
    assert entrar(liga["codigo"])[1].json()["erro"] == "codigo_liga_invalido"
    assert entrar(novo)[1].status_code == 201


def test_professor_nao_alcanca_liga_nem_aluno_de_outro(prof, liga):
    entrar(liga["codigo"])
    aluno_id = ver(prof, liga)["alunos"][0]["id"]
    outro = novo_professor("outro@exemplo.com")
    url = f"ligas/{liga['id']}"
    assert outro.get("ligas").json() == []
    respostas = [
        outro.get(url),
        outro.get(f"{url}/exportar.csv"),
        outro.patch(url, json={"nome": "Invadida"}),
        *[outro.post(f"{url}/{a}") for a in ("ativar", "encerrar", "arquivar", "desarquivar", "codigo")],
        outro.post(f"{url}/duplicar", json={"nome": "Cópia"}),
        outro.post(f"{url}/resetar", json={"confirmacao": NOME, "manter_alunos": False}),
        outro.request("DELETE", url, json={"confirmacao": NOME}),
        outro.patch(f"alunos/{aluno_id}", json={"nome": "Outro"}),
        outro.post(f"alunos/{aluno_id}/pin"),
        outro.delete(f"alunos/{aluno_id}"),
    ]
    assert [r.status_code for r in respostas] == [404] * len(respostas)
    assert ver(prof, liga)["total_alunos"] == 1


def test_exportar_csv(prof, liga):
    entrar(liga["codigo"], nome="=HYPERLINK(1)")
    r = prof.get(f"ligas/{liga['id']}/exportar.csv")
    linhas = r.content.decode("utf-8-sig").splitlines()
    assert (
        linhas[0]
        == "nome;clube;xp_total;nota;nivel;relatorios_corrigidos;relatorios_pendentes;entrou_em;ultimo_acesso_em"
    )
    assert linhas[1].startswith("'=HYPERLINK(1);Trovão Azul;0;0;estagiario;0;0;")
    assert 'filename="ciencia-de-dados-2027-1-turma-a.csv"' in r.headers["content-disposition"]
