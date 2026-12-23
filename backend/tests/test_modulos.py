"""Regras comuns a todos os módulos e as mensagens da correção. As soluções do aluno estão em test_missoes_mercado.py."""

import numpy as np
import pytest

from app import modulos
from app.carreira import jogadores
from app.servicos import correcao
from app.simulacao.sementes import derivar, gerador
from tests.test_missoes_mercado import gerar

COM_CONTEUDO = [m for m in modulos.MODULOS if modulos.disponivel(m)]


@pytest.fixture(scope="module")
def base():
    return jogadores.gerar_base(derivar("teste", "missoes"))


@pytest.mark.parametrize("modulo_id", COM_CONTEUDO)
def test_modulo_bem_formado(base, modulo_id):
    modulo = modulos.carregar(modulo_id)
    dados = gerar(base, modulo_id, 1)
    assert set(dados.tabelas) == set(modulo.tabelas)
    for nome, tabela in dados.tabelas.items():
        assert list(tabela.columns) == list(modulo.tabelas[nome]["colunas"]), nome
    for codigo in modulo.tarefas:
        assert len(modulo.da_tarefa(codigo)) >= 4
    assert modulo.tarefas == ["t1", "t2", "t3"]
    assert modulo.decisao == {"precisa": []}  # no modo carreira não há decisão da rodada
    assert modulo.gerador.decisao(dados) == []
    for nome, v in modulo.variacoes.items():
        assert v["dicas"] and set(v["tabelas"]) <= set(modulo.tabelas), nome
        # Um "texto: mais texto" sem aspas vira dicionário no YAML
        assert all(isinstance(x, str) for x in [v["titulo"], v["enunciado"], *v["dicas"]]), nome
        assert all(f"[[{t}]]" in v["enunciado"] for t in v["tabelas"]), nome
        assert "—" not in v["enunciado"] and "–" not in v["enunciado"]
        assert all("—" not in d and "–" not in d for d in v["dicas"]), nome
        assert set(v) <= {"tarefa", "tabelas", "tipo", "correcao", "titulo", "enunciado", "dicas", "revisao"}, nome
        assert callable(getattr(modulo.gerador, nome)), nome


def test_nomes_de_variacao_unicos():
    """O nome da variação identifica a solução do aluno nos testes e nos relatórios: não pode repetir."""
    vistos: dict = {}
    for m in COM_CONTEUDO:
        for v in modulos.carregar(m).variacoes:
            assert v not in vistos, (v, m, vistos.get(v))
            vistos[v] = m


# ------------------------------------------------------------ correção
TABELA = {"valor": {"colunas": ["id", "x"], "linhas": [["a", 1.0], ["b", 2.0]]}, "aceitos": None, "erros_comuns": []}


@pytest.mark.parametrize(
    ("resposta", "trecho"),
    [
        ("texto", "espera um DataFrame"),
        ({"colunas": ["id"], "linhas": [["a"], ["b"]]}, "Faltam colunas: x"),
        ({"colunas": ["id", "x", "y"], "linhas": []}, "colunas a mais: y"),
        ({"colunas": ["id", "x"], "linhas": [["a", 1], ["a", 1]]}, "repetições"),
        ({"colunas": ["id", "x"], "linhas": [["a", 1]]}, "linhas a menos"),
        ({"colunas": ["id", "x"], "linhas": [["a", 1], ["c", 2]]}, "não deveriam"),
        ({"colunas": ["id", "x"], "linhas": [["a", 1], ["b", None]]}, "ausentes na coluna x"),
        ({"colunas": ["id", "x"], "linhas": [["a", 1], ["b", "2"]]}, "precisa ser numérica"),
        ({"colunas": ["id", "x"], "linhas": [["a", 1], ["b", 9]]}, "1 de 2 valores"),
        ({"colunas": ["id", "x"], "linhas": [["a", 1], ["b"]]}, "incompletas"),
        ({"colunas": ["id", "x"], "linhas": [[["a"], 1], ["b", 2]]}, "outro tipo"),
        ({"colunas": 3}, "Não consegui ler"),
    ],
)
def test_mensagens_da_tabela(resposta, trecho):
    r = correcao.corrigir("tabela", TABELA, {"chave": "id", "tolerancia": 0.01}, resposta)
    assert not r.correta and trecho in r.mensagem


def test_numero_lista_e_categoria():
    def com(tipo, resposta, valor=None, aceitos=None, erros=(), **config):
        g = {"valor": valor, "aceitos": aceitos, "erros_comuns": erros}
        return correcao.corrigir(tipo, g, config, resposta)

    assert com("numero", 1.24, 1.25, tolerancia=0.01).correta
    assert not com("numero", 1.2, 1.25, tolerancia=0.01).correta
    assert "espera um número" in com("numero", "1.25", 1.25).mensagem
    assert not com("numero", True, 1).correta
    assert com("numero", 100, 1, erros=[[100, "está em centímetros"]]).mensagem == "está em centímetros"
    assert com("categoria", " Mediá ", aceitos=["x", "MEDIA"]).correta
    assert com("lista", ["a", "B"], ["A", "b"]).correta
    assert "ordem" in com("lista", ["b", "a"], ["a", "b"]).mensagem
    assert "2 itens" in com("lista", ["a"], ["a", "b"]).mensagem
    assert "1 de 2" in com("lista", ["a", None], ["a", "b"]).mensagem


# ------------------------------------------------------------ previsões
def gabarito_de_previsoes(metrica="mae"):
    from app.modulos import metricas

    if metrica == "mae":
        reais = np.arange(40) % 4
        baseline, referencia = np.full(40, reais.mean()), reais + np.where(np.arange(40) % 2, 0.2, -0.2)
    else:
        reais = (np.arange(40) % 4 > 1).astype(int)
        baseline, referencia = np.ones(40), reais
    valor = metricas.gabarito(metrica, range(100, 140), reais, baseline, referencia, gerador("1" * 8))
    return {"valor": valor, "aceitos": None, "erros_comuns": []}, valor


def test_previsoes_valem_xp_proporcional():
    g, valor = gabarito_de_previsoes()
    config = {"chave": "atuacao_id"}
    perfeita = correcao.corrigir("previsoes", g, config, list(map(float, valor["rotulos"])))
    assert (perfeita.correta, perfeita.fracao) == (True, 1.0) and "100% do XP" in perfeita.mensagem
    media = correcao.corrigir("previsoes", g, config, [1.5] * 40)
    assert (media.correta, media.fracao) == (True, 0.4)
    ruim = correcao.corrigir("previsoes", g, config, [9] * 40)
    assert (ruim.correta, ruim.fracao) == (False, 0.2)
    ids = valor["ids"][::-1]
    tabela = {"colunas": ["atuacao_id", "nota"], "linhas": [[i, float(valor["rotulos"][i - 100])] for i in ids]}
    assert correcao.corrigir("previsoes", g, config, tabela).fracao == 1.0


@pytest.mark.parametrize(
    ("resposta", "trecho"),
    [
        ([1] * 39, "40 linhas"),
        ([1] * 39 + [None], "não são números"),
        ({"colunas": ["x", "y"], "linhas": []}, "um DataFrame com atuacao_id"),
        ({"colunas": ["atuacao_id", "y"], "linhas": [[1, 1]]}, "exatamente as linhas do teste"),
        ("texto", "espera uma lista de previsões"),
    ],
)
def test_previsoes_recusadas(resposta, trecho):
    g, _ = gabarito_de_previsoes()
    r = correcao.corrigir("previsoes", g, {"chave": "atuacao_id"}, resposta)
    assert not r.correta and r.fracao == 0 and trecho in r.mensagem


def test_previsoes_binarias():
    g, _ = gabarito_de_previsoes("f1")
    r = correcao.corrigir("previsoes", g, {"chave": "registro_id"}, [0.7] * 40)
    assert "Envie 0 ou 1" in r.mensagem
    g, _ = gabarito_de_previsoes("auc")
    assert "predict_proba" in correcao.corrigir("previsoes", g, {"chave": "registro_id"}, [1, 0] * 20).mensagem
