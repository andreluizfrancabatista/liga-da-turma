"""A biblioteca do Colab contra a API de verdade, e os notebooks contra os módulos."""

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sqlalchemy import select

from app import modulos
from tests.conftest import RAIZ, entrar, navegador
from tests.test_atividades import abrir, gabarito

PROJETO = Path(RAIZ).parent
if not (PROJETO / "cliente").exists():
    pytest.skip("cliente/ e notebooks/ não estão nesta imagem", allow_module_level=True)
sys.path.insert(0, str(PROJETO / "cliente"))

import liga as biblioteca  # noqa: E402
from liga import _api, _sessao  # noqa: E402
from liga._converter import converter  # noqa: E402


@pytest.fixture
def conectada(prof, monkeypatch):
    """Liga iniciada, com uma aluna, e a biblioteca falando com a API de teste no lugar da internet."""
    cliente = navegador()

    def pedir(self, metodo, url, json=None, timeout=None):
        r = cliente.request(metodo, url.split("/api/v1/")[1], json=json, headers=dict(self.headers))
        r.ok = r.is_success
        return r

    monkeypatch.setattr("requests.Session.request", pedir)
    monkeypatch.setattr(_sessao, "_servidor", None)
    liga = prof.post("ligas", json={"nome": "Turma A", "configuracoes": {"tamanho": 4}}).json()
    aluna, _ = entrar(liga["codigo"])
    prof.post(f"ligas/{liga['id']}/ativar")
    return liga | {"url": f"ligas/{liga['id']}"}, aluna.get("aluno/token").json()["token"]


def test_aula_pela_biblioteca(prof, conectada, db, capsys, tmp_path, monkeypatch):
    liga, token = conectada
    with pytest.raises(biblioteca.ErroLiga, match="Conecte-se primeiro"):
        biblioteca.tarefas()
    with pytest.raises(biblioteca.ErroLiga, match="token não é válido"):
        biblioteca.conectar("liga_1_errado")
    monkeypatch.setenv("LIGA_TOKEN", token)
    biblioteca.conectar()
    assert "Trovão Azul" in capsys.readouterr().out
    with pytest.raises(biblioteca.ErroLiga, match="escolheu o seu estado"):
        biblioteca.tarefas()
    from app.carreira import universo as carreira
    from app.modelos import Aluno, Liga

    aluno = db.scalar(select(Aluno))
    carreira.criar(db, db.get(Liga, aluno.clube.liga_id), aluno, "MG")
    db.commit()
    with pytest.raises(biblioteca.ErroLiga, match="ainda não foi liberada"):
        biblioteca.tarefas()

    abrir(prof, liga)
    abrir(prof, liga)
    biblioteca.conectar(missao=2)
    assert list(biblioteca.tarefas()["situação"]) == ["a fazer"] * 3
    biblioteca.tabelas()
    biblioteca.enunciado("t1")
    biblioteca.dica("t1")
    saida = capsys.readouterr().out
    assert "### planilha" in saida and "### t1:" in saida and "Dica 1 de" in saida

    df = biblioteca.dados("planilha")
    assert isinstance(df, pd.DataFrame) and len(df) > 60
    monkeypatch.chdir(tmp_path)
    assert pd.read_csv(biblioteca.baixar("planilha")).equals(df)

    with pytest.raises(biblioteca.ErroLiga, match="três pontos"):
        biblioteca.enviar("t1", ...)
    biblioteca.enviar("t1", "zzz" if isinstance(gabarito(db, "t1"), str) else np.int64(-1))
    assert "❌" in capsys.readouterr().out
    biblioteca.enviar("t1", gabarito(db, "t1"))
    assert "1 de 1" in capsys.readouterr().out
    valor = gabarito(db, "t3")
    biblioteca.enviar("t3", np.float64(valor) if isinstance(valor, float) else valor)
    assert "correto" in capsys.readouterr().out.lower()
    assert list(biblioteca.tarefas()["situação"]) == ["concluída", "a fazer", "concluída"]
    with pytest.raises(biblioteca.ErroLiga, match="t1, t2, t3"):
        biblioteca.enunciado("t9")
    with pytest.raises(biblioteca.ErroLiga, match="Não encontrei"):
        biblioteca.dados("nada")


def test_biblioteca_antiga_avisa(conectada, monkeypatch):
    monkeypatch.setattr("app.rotas.colab.VERSAO_MINIMA", _api.VERSAO_API + 1)
    with pytest.raises(biblioteca.ErroLiga, match="desatualizada"):
        biblioteca.conectar(conectada[1])


def test_converter():
    assert converter(np.float64(1.5)) == 1.5 and type(converter(np.int64(3))) is int
    assert converter(pd.Series([1, np.nan])) == [1.0, None]
    assert converter(np.array([1, 2])) == [1, 2] and converter(np.array(5)) == 5
    assert converter(("a", "b")) == ["a", "b"]
    df = pd.DataFrame({"a": [1, 2], "b": ["x", None]}, index=[9, 9])
    assert converter(df) == {"colunas": ["a", "b"], "linhas": [[1, "x"], [2, None]]}
    for ruim in (np.inf, {1, 2}, object(), pd.Interval(0, 15)):
        with pytest.raises(biblioteca.ErroLiga):
            converter(ruim)


def test_mensagens_da_biblioteca_existem_na_api():
    from app.erros import CODIGOS

    assert set(_api.MENSAGENS) <= set(CODIGOS)


def test_notebooks_em_dia():
    spec = importlib.util.spec_from_file_location("gerar", PROJETO / "notebooks/gerar.py")
    gerador = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gerador)
    for nome, conteudo in gerador.gerar().items():
        assert (PROJETO / "notebooks" / nome).read_text(encoding="utf-8") == conteudo, "rode python notebooks/gerar.py"
    for modulo_id in filter(modulos.disponivel, modulos.MODULOS):
        modulo = modulos.carregar(modulo_id)
        assert gerador.MODULOS[modulo.notebook]["tarefas"] == modulo.tarefas
        celulas = json.loads(gerador.gerar()[modulo.notebook])["cells"]
        explorar = "".join("".join(c["source"]) for c in celulas)
        assert any(f"liga.dados('{t}')" in explorar for t in modulo.tabelas)


def test_carreira_pela_biblioteca(conectada, db, capsys, monkeypatch):
    from app.carreira import universo as carreira
    from app.modelos import Aluno, Liga

    _, token = conectada
    biblioteca.conectar(token)
    with pytest.raises(biblioteca.ErroLiga, match="escolheu o seu estado"):
        biblioteca.carreira()
    aluno = db.scalar(select(Aluno))
    carreira.criar(db, db.get(Liga, aluno.clube.liga_id), aluno, "MG")
    db.commit()

    biblioteca.carreira()
    assert "Estadual de MG" in capsys.readouterr().out
    base, temps, elenco = biblioteca.mercado(), biblioteca.temporadas(), biblioteca.meu_elenco()
    assert len(base) == 2000 and "id" in temps and len(elenco) == 18
    with pytest.raises(biblioteca.ErroLiga, match="justificativa"):
        biblioteca.scouting([1], "curto")
    with pytest.raises(biblioteca.ErroLiga, match="ids de jogadores"):
        biblioteca.scouting([99999], "Uma justificativa com tamanho suficiente.")
    biblioteca.scouting(base["id"].head(3), "Os três mais caros, só para testar o envio.")
    assert "3 alvo(s)" in capsys.readouterr().out

    # O notebook do scouting roda de ponta a ponta com a base de nível 1
    spec = importlib.util.spec_from_file_location("gerar", PROJETO / "notebooks/gerar.py")
    gerador = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gerador)
    celulas = json.loads(gerador.gerar()["14-scouting.ipynb"])["cells"]
    espaco = {"liga": biblioteca, "pd": pd, "np": np}
    for celula in celulas:
        fonte = "".join(celula["source"])
        if celula["cell_type"] == "code" and "%pip" not in fonte:
            exec(fonte, espaco)  # noqa: S102 - código do próprio projeto
    # Do jeito que vem, o notebook pede os ids e a justificativa do aluno
    assert "Escreva os ids dos jogadores na lista alvos" in capsys.readouterr().out
    # O aluno escolhe os ids e escreve a justificativa
    ultima = "".join(celulas[-1]["source"])
    ultima = ultima.replace("alvos = []", "alvos = candidatos['id'].head(3)")
    ultima = ultima.replace(
        "Escreva aqui, em poucas linhas, por que estes jogadores.", "Mais gols por 90 minutos e preço baixo."
    )
    exec(ultima, espaco)  # noqa: S102 - código do próprio projeto
    assert "Relatório enviado com 3 alvo(s)" in capsys.readouterr().out
