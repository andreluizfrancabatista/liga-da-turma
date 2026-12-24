"""Retenção, cópia dos dados do aluno e estatísticas sem dados pessoais."""

import json
from datetime import timedelta

from sqlalchemy import func, select

from app import estatisticas
from app.config import obter_config
from app.modelos import Aluno as AlunoModelo
from app.modelos import Entrega, Liga
from app.seguranca import agora
from app.servicos import limpeza
from tests.test_atividades import TEXTO, Aluno, abrir, gabarito, liga  # noqa: F401 (fixture)


def test_aluno_baixa_uma_copia_dos_proprios_dados(prof, liga, db):  # noqa: F811
    ana = Aluno(liga["codigo"], estado="MG")
    prof.post(f"{liga['url']}/ativar")
    abrir(prof, liga)
    ana.colab.get("colab/rodada")
    ana.enviar("t1", gabarito(db, "t1"))
    ana.web.put("aluno/relatorio", json={"texto": TEXTO})
    r = ana.web.get("aluno/meus-dados")
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    copia = json.loads(r.text)
    assert copia["aluno"]["nome"] == "Ana Souza" and copia["clube"]["nome"] == "Trovão Azul"
    [rodada] = copia["missoes"]
    assert rodada["relatorio"]["texto"] == TEXTO
    assert [len(t["envios"]) for t in rodada["tarefas"]] == [1, 0, 0]
    for proibido in ("gabarito", "aceitos", "qualidade", "pin_hash", "274915"):
        assert proibido not in r.text
    assert navegador_sem_login(r) == 401


def navegador_sem_login(_):
    from tests.conftest import navegador

    return navegador().get("aluno/meus-dados").status_code


def test_ligas_arquivadas_sao_excluidas_depois_do_prazo(prof, liga, db):  # noqa: F811
    Aluno(liga["codigo"])
    recente = prof.post("ligas", json={"nome": "Outra turma"}).json()
    for id_ in (liga["id"], recente["id"]):
        assert prof.post(f"ligas/{id_}/arquivar").status_code == 200
    resumo = next(r for r in prof.get("ligas?arquivadas=true").json() if r["id"] == liga["id"])
    assert resumo["excluir_em"] is not None
    dias = obter_config().retencao_arquivadas_dias
    antiga = db.get(Liga, liga["id"])
    antiga.arquivada_em = agora() - timedelta(days=dias + 1)
    db.commit()
    assert limpeza.limpar(db)["ligas"] == 1
    db.expire_all()
    assert db.get(Liga, liga["id"]) is None and db.get(Liga, recente["id"]) is not None
    assert db.scalar(select(func.count(AlunoModelo.id))) == 0
    assert db.scalar(select(func.count(Entrega.id))) == 0


def test_estatisticas_desligadas_sem_website_id(prof, liga, db, monkeypatch):  # noqa: F811
    from tests.conftest import navegador

    assert navegador().get("estatisticas").json() == {"website_id": None}
    enviados = []
    monkeypatch.setattr(estatisticas, "_enviar", enviados.append)
    ana = Aluno(liga["codigo"], estado="MG")
    prof.post(f"{liga['url']}/ativar")
    abrir(prof, liga)
    ana.colab.get("colab/rodada")
    ana.enviar("t1", gabarito(db, "t1"))
    assert enviados == []


def test_estatisticas_do_colab_sem_dado_pessoal(prof, liga, db, monkeypatch):  # noqa: F811
    monkeypatch.setattr(obter_config(), "umami_website_id", "00000000-0000-0000-0000-000000000000")
    enviados = []
    monkeypatch.setattr(estatisticas._fila, "submit", lambda _f, corpo: enviados.append(corpo))
    ana = Aluno(liga["codigo"], estado="MG")
    prof.post(f"{liga['url']}/ativar")
    abrir(prof, liga)
    ana.colab.get("colab/rodada")
    ana.enviar("t1", "errado")
    ana.enviar("t1", gabarito(db, "t1"))
    ana.enviar("t1", gabarito(db, "t1"))
    nomes = [c["payload"]["name"] for c in enviados]
    assert nomes == ["tarefa_enviada", "tarefa_enviada", "tarefa_correta", "tarefa_enviada"]
    assert {json.dumps(c["payload"]["data"]) for c in enviados} == {'{"modulo": "limpeza-1", "tarefa": "t1"}'}
    texto = json.dumps(enviados, ensure_ascii=False)
    assert "Ana" not in texto and "Trovão" not in texto and liga["codigo"] not in texto
