import csv
import io
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import pytest
from PIL import Image
from sqlalchemy import func, select

from app.modelos import Decisao, Entrega, Liga, Pacote, Partida, Relatorio, TabelaPacote, Tarefa
from app.servicos import xp
from tests.conftest import entrar, navegador, novo_professor

NOME = "Ciência de Dados 2027/1 - Turma A"
TEXTO = "Professor, o time sofre mais no fim do jogo. Recomendo reforçar a marcação."


class Aluno:
    def __init__(self, codigo, clube="Trovão Azul", nome="Ana Souza"):
        self.web, r = entrar(codigo, clube=clube, nome=nome)
        assert r.status_code == 201
        self.colab = navegador()
        self.colab.headers["Authorization"] = f"Bearer {self.web.get('aluno/token').json()['token']}"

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
    ana = Aluno(liga["codigo"])
    prof.post(f"{liga['url']}/ativar")
    return ana


def abrir(prof, liga, modulo="limpeza-1", **extras):
    r = prof.post(f"{liga['url']}/rodadas", json={"modulo": modulo} | extras)
    assert r.status_code == 201, r.text


def fechar_e_publicar(prof, liga, numero):
    assert prof.post(f"{liga['url']}/rodadas/{numero}/fechar", json={}).status_code == 200
    assert prof.post(f"{liga['url']}/rodadas/{numero}/publicar").status_code == 200


def png(largura=40, altura=30, formato="PNG", **extras) -> bytes:
    saida = io.BytesIO()
    Image.new("RGB", (largura, altura), "red").save(saida, formato, **extras)
    return saida.getvalue()


# ------------------------------------------------------------ pacote
def test_pacote_pelo_colab(prof, liga, ana, db):
    assert ana.colab.get("colab/rodada").json()["erro"] == "rodada_nao_aberta"
    abrir(prof, liga)
    rodada = ana.colab.get("colab/rodada").json()
    assert [t["codigo"] for t in rodada["tarefas"]] == ["t1", "t2", "t3"]  # sem aquecimento na primeira rodada
    assert sum(t["xp_maximo"] for t in rodada["tarefas"]) == 42  # 70% de 60
    assert [t["nome"] for t in rodada["tabelas"]] == ["cadastro"]
    tabela = pd.read_csv(io.StringIO(ana.colab.get("colab/dados/cadastro").text))
    assert list(tabela.columns) == list(rodada["tabelas"][0]["colunas"])
    sem_gzip = ana.colab.get("colab/dados/cadastro", headers={"Accept-Encoding": "identity"})
    assert sem_gzip.text == ana.colab.get("colab/dados/cadastro").text
    assert ana.colab.get("colab/dados/outra").status_code == 404
    assert db.scalar(select(func.count(Pacote.id))) == 1


def test_nada_oculto_chega_ao_aluno(prof, liga, ana):
    abrir(prof, liga, modulo="visualizacao")
    textos = [ana.colab.get("colab/rodada").text, ana.web.get("aluno/atividade").text, ana.web.get("aluno/rodada").text]
    for proibido in ("gabarito", "aceitos", "erros_comuns", "valores", "neutro", "qualidade", 'dicas":['):
        assert all(proibido not in t for t in textos), proibido


def test_site_e_colab_pedindo_juntos_criam_um_pacote_so(prof, liga, ana, db):
    abrir(prof, liga)
    with ThreadPoolExecutor(6) as grupo:
        pedidos = [ana.colab.get, ana.web.get] * 4
        caminhos = ["colab/rodada", "aluno/atividade"] * 4
        assert {r.status_code for r in grupo.map(lambda p: p[0](p[1]), zip(pedidos, caminhos, strict=True))} == {200}
    assert db.scalar(select(func.count(Pacote.id))) == 1


def test_cada_aluno_recebe_dados_proprios(prof, liga, ana):
    bia = Aluno(liga["codigo"], clube="Raio Verde", nome="Bia Lima")
    abrir(prof, liga)
    assert ana.colab.get("colab/dados/cadastro").text != bia.colab.get("colab/dados/cadastro").text


def test_repetir_modulo_traz_dados_e_variacoes_novas_com_aquecimento(prof, liga, ana, db):
    abrir(prof, liga)
    primeira = ana.colab.get("colab/dados/cadastro").text
    fechar_e_publicar(prof, liga, 1)
    vistas = []
    for numero in (2, 3, 4):
        abrir(prof, liga)
        rodada = ana.colab.get("colab/rodada").json()
        assert [t["codigo"] for t in rodada["tarefas"]] == ["aq", "t1", "t2", "t3"]
        assert rodada["tarefas"][0]["xp_maximo"] == 10
        assert "`aq_cadastro`" in rodada["tarefas"][0]["enunciado"]
        assert ana.colab.get("colab/dados/aq_cadastro").status_code == 200
        assert ana.colab.get("colab/dados/cadastro").text != primeira
        fechar_e_publicar(prof, liga, numero)
    for codigo in ("t1", "t2", "t3"):
        vistas = list(db.scalars(select(Tarefa.variacao).where(Tarefa.codigo == codigo)))
        assert len(set(vistas)) >= 3, vistas


def test_sujeira_avisa_e_nao_muda_o_gabarito(prof, liga, ana, db):
    abrir(prof, liga, modulo="visualizacao", com_sujeira=True)
    rodada = ana.colab.get("colab/rodada").json()
    assert all("sujeira" in t["enunciado"] for t in rodada["tarefas"])
    tabela = pd.read_csv(io.StringIO(ana.colab.get("colab/dados/finalizacoes").text))
    assert tabela.duplicated().any()
    assert not pd.api.types.is_numeric_dtype(tabela["xg"])
    assert ana.enviar("t2", gabarito(db, "t2")).json()["correta"]


def test_rodada_aberta_na_versao_anterior_sem_conteudo(prof, liga, ana, db, monkeypatch):
    from app.modelos import Rodada
    from app.servicos import atividades

    monkeypatch.setattr(atividades, "disponivel", lambda m: m != "knn")

    db.add(Rodada(liga_id=liga["id"], numero=1, modulo="knn", valor_xp=0))
    db.commit()
    assert ana.web.get("aluno/rodada").json()["rodada"]["modulo"] == "knn"
    assert ana.web.get("aluno/atividade").json()["erro"] == "modulo_indisponivel"
    assert ana.colab.get("colab/rodada").json()["erro"] == "modulo_indisponivel"
    fechar_e_publicar(prof, liga, 1)
    assert ana.web.get("aluno/progresso").json()["rodadas"] == []


# ------------------------------------------------------------ entregas
def test_vale_a_melhor_entrega(prof, liga, ana, db):
    abrir(prof, liga)
    versao = ana.web.get("aluno/rodada").json()["versao"]
    errada = ana.enviar("t1", -1).json()
    assert (errada["correta"], errada["xp"]) == (False, 0)
    assert ana.web.get("aluno/rodada").json()["versao"] != versao
    certa = gabarito(db, "t1")
    r = ana.enviar("T1", certa).json()
    assert (r["correta"], r["xp"], r["ja_concluida"]) == (True, 14, False)
    depois = ana.enviar("t1", -1).json()
    assert (depois["correta"], depois["xp"], depois["ja_concluida"]) == (False, 14, True)
    t1 = ana.web.get("aluno/atividade").json()["tarefas"][0]
    assert (t1["xp"], t1["tentativas"], t1["concluida"]) == (14, 3, True)
    assert db.scalar(select(func.count(Entrega.id))) == 3


def test_dicas_uma_por_vez_sem_desconto(prof, liga, ana, db):
    abrir(prof, liga)
    dicas = [ana.colab.post("colab/dicas/t3").json() for _ in range(5)]
    assert dicas[0]["dica"] and dicas[0]["numero"] == 1
    assert dicas[-1]["dica"] is None and dicas[-1]["numero"] == dicas[-1]["total"]
    valor = gabarito(db, "t3")
    assert ana.enviar("t3", {"colunas": valor["colunas"], "linhas": valor["linhas"]}).json()["xp"] == 14


@pytest.mark.parametrize(
    "corpo", [b'{"resposta": NaN}', b'{"resposta": "a\\u0000b"}', b'{"resposta": [1e999]}', b"{}", b"nada"]
)
def test_resposta_que_o_banco_nao_aceita(prof, liga, ana, corpo):
    abrir(prof, liga)
    r = ana.colab.post("colab/entregas/t1", content=corpo, headers={"Content-Type": "application/json"})
    assert (r.status_code, r.json()["erro"]) == (422, "dados_invalidos")


def test_nada_entra_depois_de_fechar(prof, liga, ana, db):
    abrir(prof, liga)
    ana.enviar("t1", 1)
    prof.post(f"{liga['url']}/rodadas/1/fechar", json={})
    for r in (
        ana.enviar("t1", 1),
        ana.colab.post("colab/dicas/t1"),
        ana.web.put("aluno/decisao", json={"escolha": {}}),
        ana.web.put("aluno/relatorio", json={"texto": TEXTO}),
        ana.web.put("aluno/relatorio/imagem", files={"imagem": png()}),
    ):
        assert r.json()["erro"] == "rodada_nao_aberta"


def test_limite_de_envios(prof, liga, ana):
    abrir(prof, liga)
    codigos = [ana.enviar("t1", -1).status_code for _ in range(61)]
    assert codigos[:60] == [200] * 60 and codigos[60] == 429


# ------------------------------------------------------------ decisão
def test_decisao_liberada_pelo_envio_e_muda_a_forca(prof, liga, ana, db):
    abrir(prof, liga, modulo="visualizacao")
    decisao = ana.web.get("aluno/atividade").json()["decisao"]
    assert (decisao["liberada"], decisao["faltam"]) == (False, ["t1"])
    assert ana.web.put("aluno/decisao", json={"escolha": {}}).json()["erro"] == "decisao_bloqueada"
    assert ana.enviar("t1", "0-0").json()["decisao_liberada"] is True  # basta enviar, mesmo errado
    decisao = ana.web.get("aluno/atividade").json()["decisao"]
    assert decisao["respostas"][0]["resposta"] == "0-0"

    for ruim in (
        {},
        {"marcacao": ["1-15"]},
        {"marcacao": ["1-15"], "pressao": []},
        {"marcacao": ["1-15", "16-30"], "pressao": ["1-15"]},
        {"marcacao": ["9-9"], "pressao": ["1-15"]},
    ):
        assert ana.web.put("aluno/decisao", json={"escolha": ruim}).json()["erro"] == "escolha_invalida"

    campos = db.scalar(select(Pacote.decisao))
    otima = {c["id"]: [max(c["valores"], key=c["valores"].get)] for c in campos}
    assert ana.web.put("aluno/decisao", json={"escolha": otima}).json()["decisao"]["escolha"] == otima
    assert db.scalar(select(Decisao.qualidade)) == 1

    prof.post(f"{liga['url']}/rodadas/1/fechar", json={})
    assert ana.web.get("aluno/progresso").json()["rodadas"] == []  # a avaliação espera a publicação
    meu = ana.web.get("aluno/estado").json()["clube"]["id"]
    for p in db.scalars(select(Partida).where(Partida.temporada == 1)):
        for lado, clube in (("mandante", p.mandante_id), ("visitante", p.visitante_id)):
            assert p.forcas[lado] == (0.16 if clube == meu else 0)
    prof.post(f"{liga['url']}/rodadas/1/publicar")
    passada = ana.web.get("aluno/progresso").json()["rodadas"][0]
    assert passada["decisao"] == "otima"
    assert passada["melhor_escolha"]["Reforçar a marcação"] == [otima["marcacao"][0] + " min"]


# ------------------------------------------------------------ relatório
def test_relatorio_com_imagem_e_correcao(prof, liga, ana):
    abrir(prof, liga, modulo="visualizacao")
    assert ana.web.put("aluno/relatorio", json={"texto": "curto"}).json()["erro"] == "relatorio_curto"
    assert ana.web.put("aluno/relatorio/imagem", files={"imagem": png()}).json()["erro"] == "sem_relatorio"
    assert ana.web.put("aluno/relatorio", json={"texto": TEXTO}).json()["relatorio"]["nota"] is None
    r = ana.web.put("aluno/relatorio/imagem", files={"imagem": png(3000, 1500, "JPEG")}).json()["relatorio"]
    assert r["tem_imagem"]
    imagem = ana.web.get(f"aluno/relatorios/{r['id']}/imagem")
    assert imagem.headers["content-type"] == "image/webp"
    assert Image.open(io.BytesIO(imagem.content)).size == (1600, 800)

    url = f"{liga['url']}/relatorios"
    assert prof.get(f"{url}/{r['id']}/imagem").content == imagem.content
    [pendente] = prof.get(url).json()
    assert (pendente["aluno"], pendente["nota"], pendente["rodada"]) == ("Ana Souza", None, 1)
    assert prof.put(f"{url}/{r['id']}", json={"nota": 4}).status_code == 422
    versao = ana.web.get("aluno/rodada").json()["versao"]
    prof.put(f"{url}/{r['id']}", json={"nota": 2, "comentario": "Bom começo."})
    assert ana.web.get("aluno/rodada").json()["versao"] != versao
    visto = ana.web.get("aluno/atividade").json()["relatorio"]
    assert (visto["nota"], visto["comentario"]) == (2, "Bom começo.")
    assert ana.web.get("aluno/progresso").json()["xp"] == 14  # 2 x 10% de 70

    # Mudar o texto devolve o relatório à fila
    ana.web.put("aluno/relatorio", json={"texto": TEXTO + " Revisado."})
    assert prof.get(url).json()[0]["nota"] is None
    assert not ana.web.delete("aluno/relatorio/imagem").json()["relatorio"]["tem_imagem"]
    assert ana.web.get(f"aluno/relatorios/{r['id']}/imagem").status_code == 404


def test_imagens_recusadas(prof, liga, ana):
    abrir(prof, liga)
    ana.web.put("aluno/relatorio", json={"texto": TEXTO})

    def enviar(conteudo):
        return ana.web.put("aluno/relatorio/imagem", files={"imagem": ("grafico.png", conteudo, "image/png")}).json()

    assert enviar(b"<svg onload=alert(1)>")["erro"] == "imagem_invalida"
    assert enviar(png(formato="GIF"))["erro"] == "imagem_invalida"
    assert enviar(png()[:60])["erro"] == "imagem_invalida"
    assert enviar(b"\x89PNG" + b"0" * (5 * 1024 * 1024))["erro"] == "imagem_grande"
    assert enviar(png(9000, 9000))["erro"] == "imagem_grande"


def test_imagem_perde_os_metadados(prof, liga, ana):
    abrir(prof, liga)
    ana.web.put("aluno/relatorio", json={"texto": TEXTO})
    exif = Image.Exif()
    exif[0x010E] = "gps-secreto"
    r = ana.web.put("aluno/relatorio/imagem", files={"imagem": png(formato="JPEG", exif=exif)}).json()["relatorio"]
    assert b"gps-secreto" not in ana.web.get(f"aluno/relatorios/{r['id']}/imagem").content


# ------------------------------------------------------------ painel e XP
def test_acompanhamento_e_xp(prof, liga, ana, db):
    Aluno(liga["codigo"], clube="Raio Verde", nome="Bia Lima")
    abrir(prof, liga)
    ana.web.get("aluno/atividade")
    ana.enviar("t1", gabarito(db, "t1"))
    ana.enviar("t2", "errado")
    ana.colab.post("colab/dicas/t2")
    ana.web.put("aluno/relatorio", json={"texto": TEXTO})
    painel = prof.get(f"{liga['url']}/rodadas/1/entregas").json()
    assert painel["tarefas"] == ["t1", "t2", "t3"]
    a, b = painel["alunos"]
    assert (a["concluidas"], a["tentadas"], a["tentativas"], a["dicas"], a["relatorio"]) == (["t1"], ["t2"], 2, 1, True)
    assert (b["nome"], b["concluidas"], b["relatorio"]) == ("Bia Lima", [], False)

    prof.patch(liga["url"], json={"configuracoes": {"xp_referencia": 28}})
    xp_ana, xp_bia = prof.get(f"{liga['url']}/xp").json()["alunos"]
    assert (xp_ana["total"], xp_ana["nota_sugerida"], xp_ana["relatorios_pendentes"]) == (14, 5, 1)
    assert (xp_ana["por_rodada"], xp_ana["por_modulo"]) == ({"1": 14}, {"limpeza-1": 14})
    assert (xp_bia["total"], xp_bia["nota_sugerida"], xp_bia["nivel"]) == (0, 0, "estagiario")
    linhas = list(
        csv.DictReader(io.StringIO(prof.get(f"{liga['url']}/exportar.csv").content.decode("utf-8-sig")), delimiter=";")
    )
    assert linhas[0]["xp_total"] == "14,0" and linhas[0]["xp_rodada_1"] == "14,0"
    assert linhas[0]["xp_limpeza-1"] == "14,0" and linhas[0]["relatorios_pendentes"] == "1"


def test_tabela_de_xp_vale_para_as_proximas_rodadas(prof, liga, ana):
    abrir(prof, liga)
    assert ana.web.get("aluno/atividade").json()["tarefas"][0]["xp_maximo"] == 14
    r = prof.patch(liga["url"], json={"configuracoes": {"xp": {"limpeza-1": 300}}}).json()["configuracoes"]
    assert (r["xp"]["limpeza-1"], r["xp"]["knn"], r["tamanho"]) == (300, 140, 4)
    assert ana.web.get("aluno/atividade").json()["tarefas"][0]["xp_maximo"] == 14
    fechar_e_publicar(prof, liga, 1)
    abrir(prof, liga)
    assert ana.web.get("aluno/atividade").json()["tarefas"][1]["xp_maximo"] == 70
    assert prof.patch(liga["url"], json={"configuracoes": {"xp": {"outro": 1}}}).status_code == 422
    nova = prof.post(f"{liga['url']}/duplicar", json={"nome": "Turma B"}).json()
    assert nova["configuracoes"]["xp"]["limpeza-1"] == 300


def test_liga_criada_antes_da_tabela_de_xp(prof, liga, ana, db):
    registro = db.get(Liga, liga["id"])
    registro.configuracoes = {"tamanho": 4, "bots_reserva": 2}
    db.commit()
    abrir(prof, liga)
    assert ana.web.get("aluno/rodada").json()["rodada"]["valor_xp"] == 60


def test_niveis():
    assert xp.nivel(0) == (("estagiario", 0), ("analista-junior", 100))
    assert xp.nivel(99.9)[0][0] == "estagiario" and xp.nivel(100)[0][0] == "analista-junior"
    assert xp.nivel(5000) == (("cientista-chefe", 1000), None)
    assert xp.nota_sugerida(50, None) is None and xp.nota_sugerida(500, 100) == 10


# ------------------------------------------------------------ exclusão e acesso
def test_remover_aluno_cancelar_e_resetar_apagam_tudo(prof, liga, ana, db):
    def total():
        return [
            db.scalar(select(func.count()).select_from(t)) for t in (Pacote, TabelaPacote, Tarefa, Entrega, Relatorio)
        ]

    def trabalhar(aluno):
        aluno.enviar("t1", 1)
        aluno.web.put("aluno/relatorio", json={"texto": TEXTO})
        assert 0 not in total()

    abrir(prof, liga)
    trabalhar(ana)
    prof.delete(f"{liga['url']}/rodadas/1")
    assert total() == [0] * 5
    abrir(prof, liga)
    trabalhar(ana)
    prof.delete(f"alunos/{prof.get(liga['url']).json()['alunos'][0]['id']}")
    assert total() == [0] * 5
    bia = Aluno(liga["codigo"], clube="Raio Verde", nome="Bia")  # chegou no meio da rodada
    trabalhar(bia)
    prof.post(f"{liga['url']}/resetar", json={"confirmacao": NOME, "manter_alunos": True})
    assert total() == [0] * 5


def test_ninguem_ve_relatorio_alheio(prof, liga, ana):
    abrir(prof, liga)
    ana.web.put("aluno/relatorio", json={"texto": TEXTO})
    r = ana.web.put("aluno/relatorio/imagem", files={"imagem": png()}).json()["relatorio"]["id"]
    bia = Aluno(liga["codigo"], clube="Raio Verde", nome="Bia Lima")
    assert bia.web.get(f"aluno/relatorios/{r}/imagem").status_code == 404
    outro = novo_professor("outro@exemplo.com")
    dele = outro.post("ligas", json={"nome": "Turma Z"}).json()["id"]
    for url in (liga["url"], f"ligas/{dele}"):
        assert outro.get(f"{url}/relatorios/{r}/imagem").status_code == 404
        assert outro.put(f"{url}/relatorios/{r}", json={"nota": 0}).status_code == 404
    for caminho in ("relatorios", "xp", "rodadas/1/entregas"):
        assert outro.get(f"{liga['url']}/{caminho}").status_code == 404


# ------------------------------------------------------------ previsões
def test_previsoes_pela_api(prof, liga, ana, db):
    abrir(prof, liga, modulo="regressao-linear", com_sujeira=True)
    rodada = ana.colab.get("colab/rodada").json()
    t3 = rodada["tarefas"][-1]
    assert t3["tipo"] == "previsoes" and "atuacao_id" not in t3["enunciado"].split("Envie")[0][-5:]
    teste = pd.read_csv(io.StringIO(ana.colab.get("colab/dados/teste_atuacoes").text))
    treino = pd.read_csv(io.StringIO(ana.colab.get("colab/dados/treino_atuacoes").text))
    assert not teste.duplicated().any() and "nota" not in teste  # o teste nunca recebe sujeira
    assert treino.duplicated().any()
    g = db.scalar(select(Tarefa.gabarito).where(Tarefa.codigo == "t3"))["valor"]
    media = ana.enviar("t3", [7.0] * len(teste)).json()
    assert "parte pública" in media["mensagem"] and media["xp"] < t3["xp_maximo"]
    certa = ana.enviar("t3", g["rotulos"]).json()
    assert (certa["correta"], certa["xp"]) == (True, t3["xp_maximo"])
    pior = ana.enviar("t3", [0] * len(teste)).json()
    assert (pior["correta"], pior["xp"]) == (False, t3["xp_maximo"])  # vale a melhor
    assert "rotulos" not in ana.colab.get("colab/rodada").text
    entregas = ana.web.get("aluno/atividade").json()["tarefas"][-1]
    assert (entregas["concluida"], entregas["tentativas"]) == (True, 3)


def test_aquecimento_nunca_pede_previsoes(prof, liga, ana, db):
    for numero in (1, 2, 3, 4, 5):
        abrir(prof, liga, modulo="regressao-logistica" if numero == 1 else "correlacao")
        ana.colab.get("colab/rodada")
        fechar_e_publicar(prof, liga, numero)
    aquecimentos = db.execute(select(Tarefa.modulo, Tarefa.tipo).where(Tarefa.codigo == "aq")).all()
    assert len(aquecimentos) == 4 and all(tipo != "previsoes" for _, tipo in aquecimentos)
