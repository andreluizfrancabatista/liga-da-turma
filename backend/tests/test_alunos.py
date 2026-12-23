from concurrent.futures import ThreadPoolExecutor

import pytest

from tests.conftest import entrar, navegador

PIN = "274915"


def login(codigo, clube="Trovão Azul", pin=PIN):
    cliente = navegador()
    return cliente, cliente.post("aluno/login", json={"codigo": codigo, "nome_clube": clube, "pin": pin})


def painel(prof, liga):
    return prof.get(f"ligas/{liga['id']}").json()


def test_entrar_assume_vaga_de_bot(prof, liga):
    cliente, r = entrar(liga["codigo"].lower())
    assert r.status_code == 201
    estado = cliente.get("aluno/estado").json()
    assert estado["clube"]["nome"] == "Trovão Azul"
    assert estado["clube"]["bot"] is False
    assert len(estado["clubes"]) == 20
    assert painel(prof, liga)["alunos"][0]["nome"] == "Ana Souza"


def test_colega_nunca_recebe_o_nome_do_aluno(liga):
    entrar(liga["codigo"], nome="Beatriz Sigilosa")
    colega, r = entrar(liga["codigo"], clube="Raio Verde", nome="Caio")
    assert "Sigilosa" not in r.text
    assert "Sigilosa" not in colega.get("aluno/estado").text


@pytest.mark.parametrize(
    ("campo", "valor", "erro"),
    [
        ("codigo", "ZZZZZZ", "codigo_liga_invalido"),
        ("pin", "1234", "pin_invalido"),
        ("pin", "12345a", "pin_invalido"),
        ("pin", "٢٧٤٩١٥", "pin_invalido"),
        ("pin", "123456", "pin_obvio"),
        ("pin", "777777", "pin_obvio"),
        ("nome_clube", "ab", "nome_invalido"),
        ("nome_clube", "x" * 31, "nome_invalido"),
        ("nome_clube", "Atlético Merda", "nome_ofensivo"),
        ("nome_clube", "Flamengo FC", "nome_clube_real"),
        ("nome_aluno", "A", "nome_invalido"),
    ],
)
def test_entrada_recusada(liga, campo, valor, erro):
    dados = {"codigo": liga["codigo"], "nome_clube": "Trovão Azul", "nome_aluno": "Ana", "pin": PIN}
    r = navegador().post("entrar", json=dados | {campo: valor})
    assert r.json()["erro"] == erro


def test_nome_de_clube_unico_sem_diferenciar_acentos(liga):
    entrar(liga["codigo"])
    assert entrar(liga["codigo"], clube="trovao  AZUL")[1].json()["erro"] == "nome_clube_em_uso"


def test_login_e_logout(liga):
    entrar(liga["codigo"])
    cliente, r = login(liga["codigo"], clube="trovao azul")
    assert r.status_code == 200
    assert cliente.post("aluno/logout").status_code == 204
    assert cliente.get("aluno/estado").status_code == 401
    assert login(liga["codigo"], pin="999111")[1].json()["erro"] == "login_invalido"
    assert login(liga["codigo"], clube="Não Existe")[1].json()["erro"] == "login_invalido"


def test_pin_bloqueia_apos_muitos_erros_e_professor_libera(prof, liga):
    entrar(liga["codigo"])
    for _ in range(10):
        assert login(liga["codigo"], pin="999111")[1].status_code == 401
    bloqueado = login(liga["codigo"])[1]
    assert bloqueado.status_code == 429
    assert int(bloqueado.headers["retry-after"]) > 800

    aluno_id = painel(prof, liga)["alunos"][0]["id"]
    novo = prof.post(f"alunos/{aluno_id}/pin").json()["pin"]
    assert login(liga["codigo"], pin=novo)[1].status_code == 200
    assert login(liga["codigo"])[1].status_code == 401


def test_redefinir_pin_encerra_sessoes(prof, liga):
    cliente, _ = entrar(liga["codigo"])
    prof.post(f"alunos/{painel(prof, liga)['alunos'][0]['id']}/pin")
    assert cliente.get("aluno/estado").status_code == 401


def test_trocar_pin_mantem_so_esta_sessao(liga):
    cliente, _ = entrar(liga["codigo"])
    laboratorio, _ = login(liga["codigo"])
    r = cliente.put("aluno/pin", json={"pin_atual": "999111", "pin_novo": "582036"})
    assert r.json()["erro"] == "login_invalido"
    assert cliente.put("aluno/pin", json={"pin_atual": PIN, "pin_novo": "582036"}).status_code == 204
    assert cliente.get("aluno/estado").status_code == 200
    assert laboratorio.get("aluno/estado").status_code == 401


def test_editar_clube(liga):
    cliente, _ = entrar(liga["codigo"])
    entrar(liga["codigo"], clube="Raio Verde")
    dados = {"nome": "Trovão Roxo", "cor_primaria": "#4a2c82", "cor_secundaria": "#FFFFFF"}
    r = cliente.put("aluno/clube", json=dados).json()
    assert (r["clube"]["nome"], r["clube"]["cor_primaria"]) == ("Trovão Roxo", "#4A2C82")
    assert cliente.put("aluno/clube", json=dados | {"nome": "Raio Verde"}).json()["erro"] == "nome_clube_em_uso"
    assert cliente.put("aluno/clube", json=dados | {"cor_primaria": "red"}).json()["erro"] == "cor_invalida"
    assert cliente.put("aluno/clube", json=dados | {"cor_primaria": "#ffffff"}).json()["erro"] == "cores_iguais"


def test_escudo(liga):
    cliente, r = entrar(liga["codigo"])
    inicial = r.json()["clube"]["escudo"]
    assert set(inicial) == {"forma", "padrao", "simbolo", "cor_simbolo", "tamanho_simbolo"}
    escudo = {
        "forma": "losango",
        "padrao": "xadrez",
        "simbolo": "coruja",
        "cor_simbolo": "preto",
        "tamanho_simbolo": "maior",
    }
    dados = {"nome": r.json()["clube"]["nome"], "cor_primaria": "#4A2C82", "cor_secundaria": "#FFFFFF"}
    assert cliente.put("aluno/clube", json=dados | {"escudo": escudo}).json()["clube"]["escudo"] == escudo
    # Sem o escudo (tela antiga), o atual fica como está
    assert cliente.put("aluno/clube", json=dados).json()["clube"]["escudo"] == escudo
    # Cor livre no símbolo, guardada em maiúsculas
    livre = cliente.put("aluno/clube", json=dados | {"escudo": {**escudo, "cor_simbolo": "#1f6fff"}}).json()
    assert livre["clube"]["escudo"]["cor_simbolo"] == "#1F6FFF"
    for cor in ("#12345", "azul", "#GGGGGG", "1F6FFF"):
        errado = cliente.put("aluno/clube", json=dados | {"escudo": {**escudo, "cor_simbolo": cor}})
        assert errado.json()["erro"] == "dados_invalidos", cor
    # Escudo salvo pela tela de antes, sem o tamanho: fica no tamanho atual
    sem_tamanho = {k: v for k, v in escudo.items() if k != "tamanho_simbolo"}
    salvo = cliente.put("aluno/clube", json=dados | {"escudo": sem_tamanho}).json()["clube"]["escudo"]
    assert salvo["tamanho_simbolo"] == "atual"
    cliente.put("aluno/clube", json=dados | {"escudo": escudo})
    for errado in (
        {**escudo, "forma": "triangulo"},
        {**escudo, "extra": 1},
        {"forma": "losango"},
        {**escudo, "tamanho_simbolo": "enorme"},
    ):
        assert cliente.put("aluno/clube", json=dados | {"escudo": errado}).json()["erro"] == "dados_invalidos"
    assert all(
        set(c["escudo"]) == set(escudo) for c in cliente.get("aluno/campeonato").json()["tabela"] for c in [c["clube"]]
    )


def test_pecas_do_escudo_iguais_no_frontend():
    import json
    from pathlib import Path

    from app.dados import escudos

    arquivo = Path(__file__).parents[2] / "frontend" / "src" / "escudo" / "pecas.json"
    if not arquivo.exists():
        pytest.skip("frontend fora do repositório")
    pecas = json.loads(arquivo.read_text(encoding="utf-8"))
    assert pecas == {
        "formas": list(escudos.FORMAS),
        "padroes": list(escudos.PADROES),
        "simbolos": list(escudos.SIMBOLOS),
        "cores_simbolo": list(escudos.CORES_SIMBOLO),
    }


def test_professor_renomeia_e_remove_aluno(prof, liga):
    cliente, r = entrar(liga["codigo"])
    clube_id = r.json()["clube"]["id"]
    aluno_id = painel(prof, liga)["alunos"][0]["id"]
    r = prof.patch(f"alunos/{aluno_id}", json={"nome": "Ana S. Lima", "nome_clube": "Raio Verde"}).json()
    assert (r["alunos"][0]["nome"], r["alunos"][0]["clube"]["nome"]) == ("Ana S. Lima", "Raio Verde")

    prof.post(f"ligas/{liga['id']}/ativar")
    depois = prof.delete(f"alunos/{aluno_id}").json()
    assert (depois["total_alunos"], depois["total_clubes"]) == (0, 20)
    # O clube continua na tabela, como bot e com outro nome
    bot = next(b for b in depois["bots"] if b["id"] == clube_id)
    assert bot["nome"] != "Raio Verde"
    assert cliente.get("aluno/estado").status_code == 401


def test_entrada_com_liga_ativa_ate_acabarem_os_bots(prof):
    liga = prof.post("ligas", json={"nome": "Turma B", "configuracoes": {"tamanho": 4, "bots_reserva": 2}}).json()
    prof.post(f"ligas/{liga['id']}/ativar")
    for i in range(4):
        assert entrar(liga["codigo"], clube=f"Clube Teste {i}")[1].status_code == 201
    assert entrar(liga["codigo"], clube="Atrasado")[1].json()["erro"] == "liga_cheia"
    assert painel(prof, liga)["total_clubes"] == 4


def test_status_da_liga_controla_o_acesso(prof, liga):
    cliente, _ = entrar(liga["codigo"])
    url = f"ligas/{liga['id']}"
    prof.post(f"{url}/ativar")
    prof.post(f"{url}/encerrar")
    assert entrar(liga["codigo"], clube="Raio Verde")[1].json()["erro"] == "liga_fechada"
    assert cliente.get("aluno/estado").json()["liga"]["status"] == "encerrada"
    prof.post(f"{url}/arquivar")
    assert cliente.get("aluno/estado").status_code == 401
    assert login(liga["codigo"])[1].json()["erro"] == "login_invalido"


def test_turma_inteira_entrando_ao_mesmo_tempo(prof, liga):
    with ThreadPoolExecutor(12) as grupo:
        respostas = list(grupo.map(lambda i: entrar(liga["codigo"], clube=f"Clube Teste {i}")[1], range(31)))
    assert {r.status_code for r in respostas} == {201}
    final = painel(prof, liga)
    assert (final["total_alunos"], final["total_clubes"]) == (31, 32)
