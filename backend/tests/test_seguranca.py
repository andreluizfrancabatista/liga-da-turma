import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from app.erros import CODIGOS
from app.modulos import MODULOS
from app.servicos.nomes import clube_real, ofensivo
from tests.conftest import RAIZ, SENHA, entrar, navegador, novo_professor


def colab(token):
    return navegador().get("colab/eu", headers={"Authorization": f"Bearer {token}"})


def test_token_do_colab(prof, liga):
    cliente, _ = entrar(liga["codigo"])
    token = cliente.get("aluno/token").json()["token"]
    eu = colab(token).json()
    assert (eu["clube"], eu["liga"], eu["status_liga"]) == ("Trovão Azul", liga["nome"], "preparacao")
    novo = cliente.post("aluno/token").json()["token"]
    assert colab(token).json()["erro"] == "token_invalido"
    assert colab(novo).status_code == 200
    prof.post(f"ligas/{liga['id']}/arquivar")
    assert colab(novo).status_code == 401


@pytest.mark.parametrize(
    "token", ["", "liga_1", "liga_1_x", "liga_99_" + "0" * 32, "liga_²_x", "liga_" + "9" * 40 + "_x"]
)
def test_token_malformado(liga, token):
    entrar(liga["codigo"])
    r = navegador().get("colab/eu", headers={"Authorization": f"Bearer {token}".encode()})
    assert r.json()["erro"] == "token_invalido"


def test_sem_login_nada_abre(liga):
    anonimo = navegador()
    for caminho in ("professor/eu", "ligas", f"ligas/{liga['id']}", "aluno/estado", "aluno/token", "colab/eu"):
        assert anonimo.get(caminho).status_code == 401, caminho


def test_cookie_de_aluno_nao_abre_o_painel(liga):
    cliente, _ = entrar(liga["codigo"])
    cliente.cookies.set("liga_professor", cliente.cookies["liga_aluno"], path="/liga-da-turma/")
    assert cliente.get("ligas").status_code == 401


def test_alteracao_com_cookie_exige_o_cabecalho(prof):
    r = prof.post("ligas", json={"nome": "Forjada"}, headers={"X-Liga": ""})
    assert r.json()["erro"] == "requisicao_recusada"
    assert prof.get("ligas").json() == []


def test_cookie_protegido(liga):
    cabecalho = entrar(liga["codigo"])[1].headers["set-cookie"].lower()
    assert "httponly" in cabecalho and "samesite=strict" in cabecalho and "path=/liga-da-turma/" in cabecalho


def test_login_professor(prof):
    ruim = {"email": "prof@exemplo.com", "senha": "errada"}
    r = navegador().post("professor/login", json=ruim)
    assert r.json()["erro"] == "login_invalido"
    assert navegador().post("professor/login", json=ruim | {"email": "x@y.z"}).json()["erro"] == "login_invalido"
    prof.post("professor/logout")
    assert prof.get("professor/eu").status_code == 401


def test_limite_do_login_do_professor_e_por_ip():
    novo_professor("prof@exemplo.com")
    certo = {"email": "prof@exemplo.com", "senha": SENHA}
    atacante = {"X-Real-IP": "203.0.113.9"}
    for _ in range(10):
        navegador().post("professor/login", json=certo | {"senha": "x"}, headers=atacante)
    assert navegador().post("professor/login", json=certo, headers=atacante).status_code == 429
    assert navegador().post("professor/login", json=certo, headers={"X-Real-IP": "198.51.100.7"}).status_code == 200


def test_erro_de_validacao_nao_devolve_o_que_foi_digitado(liga):
    r = navegador().post("entrar", json={"codigo": liga["codigo"], "pin": "segredo-digitado", "extra": 1})
    assert r.json()["erro"] == "dados_invalidos"
    assert "segredo-digitado" not in r.text


@pytest.mark.parametrize(
    "nome", ["merda", "M3RDA FC", "Merdaaa", "p u t a", "Time do Cu", "Caralhada", "Pût@", "Unidos da Bucet4"]
)
def test_filtro_bloqueia(nome):
    assert ofensivo(nome)


@pytest.mark.parametrize(
    "nome",
    ["Curitibanos", "Cubatão", "Computação FC", "Ouro Preto", "Pau Brasil", "Pica-pau", "Deputados", "Galo de Ouro",
     "Análise FC", "Os Cupins", "Sexta-feira", "Dados e Cia", "Escutadores", "Trovão 2000", "Reputação"],
)  # fmt: skip
def test_filtro_nao_barra_nomes_comuns(nome):
    assert not ofensivo(nome)


def test_clubes_reais():
    assert clube_real("Esporte Clube Bahia") and clube_real("São Paulo F.C.") and clube_real("Santos")
    assert not clube_real("Santos Dumont FC") and not clube_real("Atlético Porto Candeia")


def test_interface_traduz_todos_os_erros():
    arquivo = Path(RAIZ).parent / "frontend/src/i18n/pt-BR.json"
    if not arquivo.exists():
        pytest.skip("frontend não está nesta imagem")
    textos = json.loads(arquivo.read_text(encoding="utf-8"))
    assert set(CODIGOS) <= set(textos["erros"])
    assert set(MODULOS) | {"abertura", "festa"} == set(textos["modulos"])  # as duas do modo carreira


def cli(*args, entrada=""):
    return subprocess.run(
        [sys.executable, "-m", "app.cli", *args], input=entrada, capture_output=True, text=True, cwd=RAIZ
    )


def test_cli_cria_conta_e_troca_senha():
    criar = ["criar-professor", "--email", "Novo@Exemplo.com", "--nome", "Novo"]
    assert cli(*criar, entrada="curta\n").returncode != 0
    assert cli(*criar, entrada="uma senha bem longa\n").returncode == 0
    assert cli(*criar, entrada="uma senha bem longa\n").returncode != 0
    acesso = {"email": "novo@exemplo.com", "senha": "uma senha bem longa"}
    cliente = navegador()
    assert cliente.post("professor/login", json=acesso).status_code == 200
    assert cli("trocar-senha", "--email", "novo@exemplo.com", entrada="outra senha longa\n").returncode == 0
    assert cliente.get("professor/eu").status_code == 401
    assert cli("desativar-professor", "--email", "novo@exemplo.com").returncode == 0
    r = navegador().post("professor/login", json=acesso | {"senha": "outra senha longa"})
    assert r.status_code == 401
    assert re.search(r"novo@exemplo.com\tNovo\tdesativado\t0", cli("listar-professores").stdout)


def test_migracao_corresponde_aos_modelos():
    r = subprocess.run([sys.executable, "-m", "alembic", "check"], capture_output=True, text=True, cwd=RAIZ)
    assert r.returncode == 0, r.stdout + r.stderr
