"""Pacote, entregas, dicas e relatório de uma missão. Liberar e prazo: test_carreira_missoes."""

import csv
import io
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import pytest
from PIL import Image
from sqlalchemy import func, select

from app.banco import nova_sessao
from app.modelos import Entrega, Pacote, Relatorio, Rodada, TabelaPacote, Tarefa
from app.servicos import xp
from tests.conftest import entrar, navegador, novo_professor

NOME = "Ciência de Dados 2027/1 - Turma A"
TEXTO = "Professor, o time sofre mais no fim do jogo. Recomendo reforçar a marcação."


class Aluno:
    def __init__(self, codigo, clube="Trovão Azul", nome="Ana Souza", estado=None):
        self.web, r = entrar(codigo, clube=clube, nome=nome)
        assert r.status_code == 201
        self.colab = navegador()
        self.colab.headers["Authorization"] = f"Bearer {self.web.get('aluno/token').json()['token']}"
        if estado:
            assert self.web.post("aluno/carreira", json={"estado": estado}).status_code == 201

    def enviar(self, codigo, resposta):
        return self.colab.post(f"colab/entregas/{codigo}", json={"resposta": resposta})


def gabarito(db, codigo, aluno=None):
    """A resposta certa, direto do banco."""
    consulta = select(Tarefa.tipo, Tarefa.gabarito).join(Pacote).where(Tarefa.codigo == codigo)
    if aluno:
        consulta = consulta.where(Pacote.aluno_id == aluno)
    tipo, g = db.execute(consulta.order_by(Tarefa.id.desc())).first()
    return g["aceitos"][0] if g["aceitos"] is not None else g["valor"]


@pytest.fixture
def liga(prof):
    liga = prof.post("ligas", json={"nome": NOME, "configuracoes": {"tamanho": 4}}).json()
    return liga | {"url": f"ligas/{liga['id']}"}


@pytest.fixture
def ana(prof, liga):
    """Sem estado: os testes da carreira escolhem o estado."""
    ana = Aluno(liga["codigo"])
    prof.post(f"{liga['url']}/ativar")
    return ana


@pytest.fixture
def ana_mg(prof, liga):
    ana = Aluno(liga["codigo"], estado="MG")
    prof.post(f"{liga['url']}/ativar")
    return ana


def abrir(prof, liga, modulo="limpeza-1"):
    """Uma missão avulsa com o módulo pedido, direto no banco: a próxima na numeração da liga."""
    with nova_sessao() as db:
        numero = (db.scalar(select(func.max(Rodada.numero)).where(Rodada.liga_id == liga["id"])) or 0) + 1
        db.add(Rodada(liga_id=liga["id"], numero=numero, modulo=modulo, valor_xp=0))
        db.commit()
    return numero


def encerrar(prof, liga, numero):
    assert prof.post(f"{liga['url']}/missoes/{numero}/encerrar").status_code == 200


def png(largura=40, altura=30, formato="PNG", **extras) -> bytes:
    saida = io.BytesIO()
    Image.new("RGB", (largura, altura), "red").save(saida, formato, **extras)
    return saida.getvalue()


# ------------------------------------------------------------ pacote
def test_pacote_pelo_colab(prof, liga, ana, db):
    assert ana.colab.get("colab/rodada").json()["erro"] == "sem_universo"
    ana.web.post("aluno/carreira", json={"estado": "MG"})
    assert ana.colab.get("colab/rodada").json()["erro"] == "missao_nao_liberada"
    abrir(prof, liga)
    abrir(prof, liga)
    rodada = ana.colab.get("colab/rodada", headers={"X-Missao": "2"}).json()
    assert rodada["numero"] == 2 and [t["codigo"] for t in rodada["tarefas"]] == ["t1", "t2", "t3"]
    assert [t["xp_maximo"] for t in rodada["tarefas"]] == [1, 1, 2]
    assert [t["nome"] for t in rodada["tabelas"]] == ["planilha"]
    tabela = pd.read_csv(io.StringIO(ana.colab.get("colab/dados/planilha", headers={"X-Missao": "2"}).text))
    assert list(tabela.columns) == list(rodada["tabelas"][0]["colunas"])
    assert ana.colab.get("colab/dados/outra", headers={"X-Missao": "2"}).status_code == 404
    assert ana.colab.get("colab/rodada").json()["numero"] == 1  # sem cabeçalho: a primeira pendente
    assert db.scalar(select(func.count(Pacote.id))) == 2


def test_nada_oculto_chega_ao_aluno(prof, liga, ana_mg):
    abrir(prof, liga, modulo="visualizacao")
    textos = [ana_mg.colab.get("colab/rodada").text, ana_mg.web.get("aluno/atividade").text]
    for proibido in ('"gabarito"', '"aceitos"', '"erros_comuns"', '"nota"', '"potencial"', 'dicas":['):
        assert all(proibido not in t for t in textos), proibido


def test_site_e_colab_pedindo_juntos_criam_um_pacote_so(prof, liga, ana_mg, db):
    abrir(prof, liga)
    with ThreadPoolExecutor(6) as grupo:
        pedidos = [ana_mg.colab.get, ana_mg.web.get] * 4
        caminhos = ["colab/rodada", "aluno/atividade"] * 4
        assert {r.status_code for r in grupo.map(lambda p: p[0](p[1]), zip(pedidos, caminhos, strict=True))} == {200}
    assert db.scalar(select(func.count(Pacote.id))) == 1


def test_cada_aluno_recebe_dados_proprios(prof, liga, ana_mg):
    bia = Aluno(liga["codigo"], clube="Raio Verde", nome="Bia Lima", estado="BA")
    abrir(prof, liga)
    assert ana_mg.colab.get("colab/dados/planilha").text != bia.colab.get("colab/dados/planilha").text


def test_modulo_sem_conteudo(prof, liga, ana_mg, monkeypatch):
    from app.servicos import atividades

    monkeypatch.setattr(atividades, "disponivel", lambda m: m != "knn")
    abrir(prof, liga, modulo="knn")
    assert ana_mg.web.get("aluno/atividade").json()["erro"] == "modulo_indisponivel"
    assert ana_mg.colab.get("colab/rodada").json()["erro"] == "modulo_indisponivel"


# ------------------------------------------------------------ entregas
def test_vale_a_melhor_entrega(prof, liga, ana_mg, db):
    abrir(prof, liga)
    abrir(prof, liga)
    missao = {"X-Missao": "2"}
    ana_mg.colab.get("colab/rodada", headers=missao)
    versao = ana_mg.web.get("aluno/versao").json()["versao"]

    def enviar(resposta):
        return ana_mg.colab.post("colab/entregas/t3", headers=missao, json={"resposta": resposta}).json()

    errada = enviar(-1)
    assert (errada["correta"], errada["xp"]) == (False, 0)
    assert ana_mg.web.get("aluno/versao").json()["versao"] != versao
    r = enviar(gabarito(db, "t3"))
    assert (r["correta"], r["xp"], r["ja_concluida"]) == (True, 2, False)
    depois = enviar(-1)
    assert (depois["correta"], depois["xp"], depois["ja_concluida"]) == (False, 2, True)
    t3 = ana_mg.web.get("aluno/atividade?missao=2").json()["tarefas"][2]
    assert (t3["xp"], t3["tentativas"], t3["concluida"]) == (2, 3, True)
    assert db.scalar(select(func.count(Entrega.id))) == 3


def test_dicas_uma_por_vez_sem_desconto(prof, liga, ana_mg, db):
    abrir(prof, liga)
    dicas = [ana_mg.colab.post("colab/dicas/t3").json() for _ in range(5)]
    assert dicas[0]["dica"] and dicas[0]["numero"] == 1
    assert dicas[-1]["dica"] is None and dicas[-1]["numero"] == dicas[-1]["total"]
    r = ana_mg.enviar("t3", gabarito(db, "t3")).json()
    assert r["xp"] == r["xp_maximo"]


@pytest.mark.parametrize(
    "corpo", [b'{"resposta": NaN}', b'{"resposta": "a\\u0000b"}', b'{"resposta": [1e999]}', b"{}", b"nada"]
)
def test_resposta_que_o_banco_nao_aceita(prof, liga, ana_mg, corpo):
    abrir(prof, liga)
    r = ana_mg.colab.post("colab/entregas/t1", content=corpo, headers={"Content-Type": "application/json"})
    assert (r.status_code, r.json()["erro"]) == (422, "dados_invalidos")


def test_prazo_encerrado_fecha_o_relatorio(prof, liga, ana_mg):
    numero = abrir(prof, liga)
    ana_mg.enviar("t1", 1)
    encerrar(prof, liga, numero)
    for r in (
        ana_mg.web.put("aluno/relatorio", json={"texto": TEXTO}),
        ana_mg.web.put("aluno/relatorio/imagem", files={"imagem": png()}),
    ):
        assert r.json()["erro"] == "prazo_encerrado"
    assert ana_mg.enviar("t1", 1).status_code == 200  # tarefas ainda entram, com atraso


def test_liga_encerrada_nao_aceita_entregas(prof, liga, ana_mg):
    abrir(prof, liga)
    prof.post(f"{liga['url']}/encerrar")
    assert ana_mg.enviar("t1", 1).json()["erro"] == "liga_nao_ativa"
    assert ana_mg.web.put("aluno/relatorio", json={"texto": TEXTO}).json()["erro"] == "liga_nao_ativa"


def test_limite_de_envios(prof, liga, ana_mg):
    abrir(prof, liga)
    codigos = [ana_mg.enviar("t1", -1).status_code for _ in range(61)]
    assert codigos[:60] == [200] * 60 and codigos[60] == 429


# ------------------------------------------------------------ relatório
def test_relatorio_com_imagem_e_correcao(prof, liga, ana_mg):
    abrir(prof, liga)
    abrir(prof, liga, modulo="visualizacao")
    url_aluno = "aluno/relatorio?missao=2"
    assert ana_mg.web.put(url_aluno, json={"texto": "curto"}).json()["erro"] == "relatorio_curto"
    imagem_url = "aluno/relatorio/imagem?missao=2"
    assert ana_mg.web.put(imagem_url, files={"imagem": png()}).json()["erro"] == "sem_relatorio"
    assert ana_mg.web.put(url_aluno, json={"texto": TEXTO}).json()["relatorio"]["nota"] is None
    r = ana_mg.web.put(imagem_url, files={"imagem": png(3000, 1500, "JPEG")}).json()["relatorio"]
    assert r["tem_imagem"]
    imagem = ana_mg.web.get(f"aluno/relatorios/{r['id']}/imagem")
    assert imagem.headers["content-type"] == "image/webp"
    assert Image.open(io.BytesIO(imagem.content)).size == (1600, 800)

    url = f"{liga['url']}/relatorios"
    assert prof.get(f"{url}/{r['id']}/imagem").content == imagem.content
    [pendente] = prof.get(url).json()
    assert (pendente["aluno"], pendente["nota"], pendente["rodada"]) == ("Ana Souza", None, 2)
    assert prof.put(f"{url}/{r['id']}", json={"nota": 4}).status_code == 422
    versao = ana_mg.web.get("aluno/versao").json()["versao"]
    prof.put(f"{url}/{r['id']}", json={"nota": 2, "comentario": "Bom começo."})
    assert ana_mg.web.get("aluno/versao").json()["versao"] != versao
    visto = ana_mg.web.get("aluno/atividade?missao=2").json()["relatorio"]
    assert (visto["nota"], visto["comentario"]) == (2, "Bom começo.")
    assert ana_mg.web.get("aluno/progresso").json()["xp"] == 2  # cada ponto da nota vale 1 XP

    # Mudar o texto devolve o relatório à fila
    ana_mg.web.put(url_aluno, json={"texto": TEXTO + " Revisado."})
    assert prof.get(url).json()[0]["nota"] is None
    assert not ana_mg.web.delete(imagem_url).json()["relatorio"]["tem_imagem"]
    assert ana_mg.web.get(f"aluno/relatorios/{r['id']}/imagem").status_code == 404


def test_imagens_recusadas(prof, liga, ana_mg):
    abrir(prof, liga)
    ana_mg.web.put("aluno/relatorio", json={"texto": TEXTO})

    def enviar(conteudo):
        return ana_mg.web.put("aluno/relatorio/imagem", files={"imagem": ("grafico.png", conteudo, "image/png")}).json()

    assert enviar(b"<svg onload=alert(1)>")["erro"] == "imagem_invalida"
    assert enviar(png(formato="GIF"))["erro"] == "imagem_invalida"
    assert enviar(png()[:60])["erro"] == "imagem_invalida"
    assert enviar(b"\x89PNG" + b"0" * (5 * 1024 * 1024))["erro"] == "imagem_grande"
    assert enviar(png(9000, 9000))["erro"] == "imagem_grande"


def test_imagem_perde_os_metadados(prof, liga, ana_mg):
    abrir(prof, liga)
    ana_mg.web.put("aluno/relatorio", json={"texto": TEXTO})
    exif = Image.Exif()
    exif[0x010E] = "gps-secreto"
    r = ana_mg.web.put("aluno/relatorio/imagem", files={"imagem": png(formato="JPEG", exif=exif)}).json()["relatorio"]
    assert b"gps-secreto" not in ana_mg.web.get(f"aluno/relatorios/{r['id']}/imagem").content


# ------------------------------------------------------------ XP e exportação
def test_xp_e_exportacao(prof, liga, ana_mg, db):
    Aluno(liga["codigo"], clube="Raio Verde", nome="Bia Lima")
    abrir(prof, liga)
    abrir(prof, liga)
    missao = {"X-Missao": "2"}
    ana_mg.colab.get("colab/rodada", headers=missao)
    ana_mg.colab.post("colab/entregas/t3", headers=missao, json={"resposta": gabarito(db, "t3")})
    ana_mg.web.put("aluno/relatorio?missao=2", json={"texto": TEXTO})
    linhas = list(
        csv.DictReader(io.StringIO(prof.get(f"{liga['url']}/exportar.csv").content.decode("utf-8-sig")), delimiter=";")
    )
    ana, bia = linhas
    assert (ana["nome"], ana["xp_total"], ana["nota"], ana["nivel"]) == ("Ana Souza", "2", "0,2", "estagiario")
    assert ana["xp_missao_2"] == "2" and ana["xp_missao_1"] == "0" and ana["relatorios_pendentes"] == "1"
    assert (bia["nome"], bia["xp_total"]) == ("Bia Lima", "0")


def test_niveis():
    assert xp.nivel(0) == (("estagiario", 0), ("analista-junior", 20))
    assert xp.nivel(59)[0][0] == "analista" and xp.nivel(60)[0][0] == "cientista"
    assert xp.nivel(100) == (("cientista-chefe", 90), None)


# ------------------------------------------------------------ exclusão e acesso
def test_remover_aluno_e_resetar_apagam_tudo(prof, liga, ana_mg, db):
    def total():
        return [
            db.scalar(select(func.count()).select_from(t)) for t in (Pacote, TabelaPacote, Tarefa, Entrega, Relatorio)
        ]

    def trabalhar(aluno):
        aluno.enviar("t1", 1)
        aluno.web.put("aluno/relatorio", json={"texto": TEXTO})
        assert 0 not in total()

    abrir(prof, liga)
    trabalhar(ana_mg)
    prof.delete(f"alunos/{prof.get(liga['url']).json()['alunos'][0]['id']}")
    assert total() == [0] * 5
    bia = Aluno(liga["codigo"], clube="Raio Verde", nome="Bia", estado="BA")  # chegou no meio da missão
    trabalhar(bia)
    prof.post(f"{liga['url']}/resetar", json={"confirmacao": NOME, "manter_alunos": True})
    assert total() == [0] * 5
    assert bia.web.get("aluno/carreira").json()["universo"] is None  # o estado é escolhido de novo


def test_ninguem_ve_relatorio_alheio(prof, liga, ana_mg):
    abrir(prof, liga)
    ana_mg.web.put("aluno/relatorio", json={"texto": TEXTO})
    r = ana_mg.web.put("aluno/relatorio/imagem", files={"imagem": png()}).json()["relatorio"]["id"]
    bia = Aluno(liga["codigo"], clube="Raio Verde", nome="Bia Lima")
    assert bia.web.get(f"aluno/relatorios/{r}/imagem").status_code == 404
    outro = novo_professor("outro@exemplo.com")
    dele = outro.post("ligas", json={"nome": "Turma Z"}).json()["id"]
    for url in (liga["url"], f"ligas/{dele}"):
        assert outro.get(f"{url}/relatorios/{r}/imagem").status_code == 404
        assert outro.put(f"{url}/relatorios/{r}", json={"nota": 0}).status_code == 404
    for caminho in ("relatorios", "missoes", "exportar.csv"):
        assert outro.get(f"{liga['url']}/{caminho}").status_code == 404


# ------------------------------------------------------------ previsões
def test_previsoes_pela_api(prof, liga, ana_mg, db):
    abrir(prof, liga, modulo="regressao-logistica")
    rodada = ana_mg.colab.get("colab/rodada").json()
    t3 = rodada["tarefas"][-1]
    assert t3["tipo"] == "previsoes"
    candidatos = pd.read_csv(io.StringIO(ana_mg.colab.get("colab/dados/candidatos").text))
    assert "lesionou" not in candidatos
    g = db.scalar(select(Tarefa.gabarito).where(Tarefa.codigo == "t3"))["valor"]
    assert g["ids"] == candidatos["id"].tolist()
    binaria = g["metrica"] in ("f1", "acuracia_balanceada")
    certa = ana_mg.enviar("t3", g["rotulos"] if binaria else [float(r) for r in g["rotulos"]]).json()
    assert (certa["correta"], certa["xp"]) == (True, t3["xp_maximo"])
    invertida = [1 - r for r in g["rotulos"]] if binaria else [1 - r + i * 1e-6 for i, r in enumerate(g["rotulos"])]
    pior = ana_mg.enviar("t3", invertida).json()
    assert (pior["correta"], pior["xp"]) == (False, t3["xp_maximo"])  # vale a melhor
    assert "rotulos" not in ana_mg.colab.get("colab/rodada").text
    entregas = ana_mg.web.get("aluno/atividade").json()["tarefas"][-1]
    assert (entregas["concluida"], entregas["tentativas"]) == (True, 2)
