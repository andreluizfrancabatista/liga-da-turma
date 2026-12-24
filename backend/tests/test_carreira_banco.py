"""Modo carreira: empréstimos ao banco (o professor) e o professor desfazendo um nível de departamento."""

from app.carreira import economia
from tests import test_atividades, test_carreira_economia
from tests.conftest import novo_professor
from tests.test_carreira_economia import conferir_caixa, gestao

liga = test_atividades.liga
ana = test_atividades.ana
ana_mg = test_carreira_economia.ana_mg
MOTIVO = "Gastei tudo no estádio e fiquei sem dinheiro para repor os lesionados."


def test_pedir_e_aprovar_com_outro_valor(prof, liga, ana_mg, db):
    assert (
        ana_mg.web.post("aluno/carreira/emprestimos", json={"valor": 800_000, "justificativa": "curta"}).status_code
        == 422
    )
    g = ana_mg.web.post("aluno/carreira/emprestimos", json={"valor": 800_000, "justificativa": MOTIVO}).json()
    assert g["emprestimos"][0]["status"] == "pendente" and g["caixa"] == economia.CAIXA_INICIAL
    outro = ana_mg.web.post("aluno/carreira/emprestimos", json={"valor": 100_000, "justificativa": MOTIVO}).json()
    assert outro["erro"] == "emprestimo_pendente"

    [pedido] = prof.get(f"{liga['url']}/emprestimos").json()
    assert (pedido["aluno"], pedido["valor_pedido"], pedido["caixa"]) == ("Ana Souza", 800_000, economia.CAIXA_INICIAL)
    url = f"{liga['url']}/emprestimos/{pedido['id']}"
    resposta = {"aprovar": True, "valor": 500_000, "resposta": "Metade agora; o resto depende da próxima missão."}
    assert prof.post(url, json=resposta).json()[0]["status"] == "aprovado"
    assert prof.post(url, json=resposta).json()["erro"] == "emprestimo_respondido"

    g = gestao(ana_mg)
    assert g["caixa"] == economia.CAIXA_INICIAL + 500_000
    assert g["extrato"][0]["descricao"] == "Empréstimo do banco" and g["extrato"][0]["valor"] == 500_000
    assert g["emprestimos"][0]["valor_concedido"] == 500_000 and g["emprestimos"][0]["resposta"].startswith("Metade")
    conferir_caixa(db)


def test_aprovar_sem_valor_concede_o_pedido_e_recusar_nao_mexe_no_caixa(prof, liga, ana_mg, db):
    ana_mg.web.post("aluno/carreira/emprestimos", json={"valor": 300_000, "justificativa": MOTIVO})
    [pedido] = prof.get(f"{liga['url']}/emprestimos").json()
    prof.post(f"{liga['url']}/emprestimos/{pedido['id']}", json={"aprovar": True})
    assert gestao(ana_mg)["caixa"] == economia.CAIXA_INICIAL + 300_000

    ana_mg.web.post("aluno/carreira/emprestimos", json={"valor": 300_000, "justificativa": MOTIVO})
    pendente = prof.get(f"{liga['url']}/emprestimos").json()[0]
    assert pendente["status"] == "pendente"  # os pendentes vêm primeiro
    prof.post(f"{liga['url']}/emprestimos/{pendente['id']}", json={"aprovar": False, "resposta": "Ainda não."})
    g = gestao(ana_mg)
    assert g["caixa"] == economia.CAIXA_INICIAL + 300_000 and g["emprestimos"][0]["status"] == "recusado"
    conferir_caixa(db)


def test_pedido_de_outra_liga_nao_e_encontrado(prof, liga, ana_mg, db):
    ana_mg.web.post("aluno/carreira/emprestimos", json={"valor": 300_000, "justificativa": MOTIVO})
    [pedido] = prof.get(f"{liga['url']}/emprestimos").json()
    outra = prof.post("ligas", json={"nome": "Outra turma"}).json()
    assert prof.post(f"ligas/{outra['id']}/emprestimos/{pedido['id']}", json={"aprovar": True}).json()["erro"] == (
        "nao_encontrado"
    )


def test_professor_desfaz_o_ultimo_nivel(prof, liga, ana_mg, db):
    ana_mg.web.post("aluno/carreira/departamentos/estadio")
    aluno_id = prof.get(f"{liga['url']}/carreira").json()[0]["aluno_id"]
    visto = prof.get(f"alunos/{aluno_id}/carreira").json()
    estadio = next(d for d in visto["departamentos"] if d["nome"] == "estadio")
    assert (estadio["nivel"], estadio["devolucao"]) == (2, economia.CUSTO_NIVEL[2])
    depois = prof.post(f"alunos/{aluno_id}/carreira/departamentos/estadio/desfazer").json()
    assert next(d for d in depois["departamentos"] if d["nome"] == "estadio")["nivel"] == 1
    assert depois["caixa"] == economia.CAIXA_INICIAL
    assert depois["extrato"][0]["descricao"] == "Ajuste do professor: Estádio volta ao nível 1"
    assert prof.post(f"alunos/{aluno_id}/carreira/departamentos/estadio/desfazer").json()["erro"] == "nivel_minimo"
    assert prof.post(f"alunos/{aluno_id}/carreira/departamentos/cantina/desfazer").json()["erro"] == "nao_encontrado"
    conferir_caixa(db)


def test_aluno_sem_carreira_e_outro_professor(prof, liga, ana):
    aluno_id = prof.get(liga["url"]).json()["alunos"][0]["id"]
    assert prof.get(f"alunos/{aluno_id}/carreira").json()["erro"] == "sem_universo"
    outro = novo_professor("outro@exemplo.com")
    assert outro.get(f"alunos/{aluno_id}/carreira").status_code == 404
    assert outro.get(f"{liga['url']}/emprestimos").status_code == 404
