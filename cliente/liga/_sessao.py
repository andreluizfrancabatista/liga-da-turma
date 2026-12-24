"""As funções que o aluno chama."""

import io
import os
from getpass import getpass
from pathlib import Path

import numpy as np
import pandas as pd

from liga._api import VERSAO_API, ErroLiga, Servidor
from liga._converter import converter

_servidor: Servidor | None = None


def _conectado() -> Servidor:
    if _servidor is None:
        raise ErroLiga("Conecte-se primeiro: rode liga.conectar() e informe o seu token.")
    return _servidor


def _xp(valor: float) -> str:
    return f"{valor:g}".replace(".", ",")


def _mostrar(texto: str) -> None:
    """Markdown formatado no Colab; texto puro fora dele."""
    try:
        from IPython import get_ipython
        from IPython.display import Markdown, display
    except ImportError:
        get_ipython = None
    if get_ipython is not None and get_ipython() is not None:
        display(Markdown(texto))
    else:
        print(texto)


def _token_guardado() -> str | None:
    """Variável de ambiente ou a aba Secrets (chave) do Colab, com o nome LIGA_TOKEN."""
    if os.environ.get("LIGA_TOKEN"):
        return os.environ["LIGA_TOKEN"]
    try:
        from google.colab import userdata

        return userdata.get("LIGA_TOKEN")
    except Exception:  # fora do Colab, sem o segredo ou sem permissão: segue e pergunta
        return None


def conectar(token: str | None = None, url: str | None = None, missao: int | None = None) -> None:
    """Conecta ao jogo. Sem argumentos, pergunta o token sem deixá-lo gravado no notebook.

    No modo carreira, `missao` diz de qual missão são as tarefas deste notebook.
    """
    global _servidor
    token = token or _token_guardado() or getpass("Cole o seu token da Liga da turma e tecle Enter: ")
    servidor = Servidor(token.strip(), url)
    if missao is not None:
        servidor.http.headers["X-Missao"] = str(int(missao))
    eu = servidor.pedir("GET", "eu").json()
    if eu.get("versao_minima", 1) > VERSAO_API:
        raise ErroLiga("Esta biblioteca está desatualizada. Rode de novo a célula de instalação e reinicie a sessão.")
    _servidor = servidor
    print(f"Conectado: {eu['clube']}, na liga {eu['liga']}." + (f" Missão {missao}." if missao else ""))
    if eu["status_liga"] != "ativa":
        print("A liga não está em andamento agora, então ainda não há tarefas.")


def _rodada() -> dict:
    return _conectado().pedir("GET", "rodada").json()


def _tarefa(codigo: str) -> dict | None:
    lista = _rodada()["tarefas"]
    procurado = str(codigo).strip().lower()
    for tarefa in lista:
        if tarefa["codigo"] == procurado:
            return tarefa
    if procurado == "aq":
        print("Esta rodada não tem aquecimento: ele começa na segunda rodada da liga.")
        return None
    raise ErroLiga(f"Não existe a tarefa {codigo!r}. As desta rodada são: {', '.join(t['codigo'] for t in lista)}.")


def _situacao(t: dict) -> str:
    if t["concluida"]:
        return "concluída"
    return f"tentou {t['tentativas']}x" if t["tentativas"] else "a fazer"


def tarefas() -> pd.DataFrame:
    """As tarefas da rodada, com a situação e o XP de cada uma."""
    linhas = [
        {
            "tarefa": t["codigo"],
            "título": t["titulo"],
            "situação": _situacao(t),
            "XP": f"{_xp(t['xp'])} de {_xp(t['xp_maximo'])}",
            "dicas vistas": f"{t['dicas_vistas']} de {t['total_dicas']}",
        }
        for t in _rodada()["tarefas"]
    ]
    return pd.DataFrame(linhas).set_index("tarefa")


def tabelas() -> None:
    """Mostra as tabelas da rodada e o significado de cada coluna."""
    partes = []
    for t in _rodada()["tabelas"]:
        partes += [f"### {t['nome']}", t["descricao"], ""]
        partes += [f"- `{coluna}`: {texto}" for coluna, texto in t["colunas"].items()] + [""]
    _mostrar("\n".join(partes))


def _csv(nome: str) -> bytes:
    return _conectado().pedir("GET", f"dados/{str(nome).strip()}").content


def dados(nome: str) -> pd.DataFrame:
    """Uma tabela da rodada, lida com pd.read_csv e sem nenhum tratamento."""
    return pd.read_csv(io.BytesIO(_csv(nome)))


def baixar(nome: str) -> str:
    """Salva a tabela como arquivo CSV e devolve o nome dele, para você mesmo abrir com pd.read_csv."""
    arquivo = Path(f"{nome}.csv")
    arquivo.write_bytes(_csv(nome))
    return str(arquivo)


def enunciado(codigo: str) -> None:
    """Mostra o que a tarefa pede."""
    t = _tarefa(codigo)
    if t:
        _mostrar(f"### {t['codigo']}: {t['titulo']} ({_xp(t['xp_maximo'])} XP)\n\n{t['enunciado']}")


def dica(codigo: str) -> None:
    """Mostra a próxima dica da tarefa. Fica registrado, mas não tira XP."""
    t = _tarefa(codigo)
    if not t:
        return
    d = _conectado().pedir("POST", f"dicas/{t['codigo']}").json()
    if d["dica"]:
        _mostrar(f"**Dica {d['numero']} de {d['total']}:** {d['dica']}")
    else:
        print("Você já viu todas as dicas desta tarefa. Peça ajuda ao professor.")


def enviar(codigo: str, resposta) -> None:
    """Envia a resposta e mostra a correção. Vale a melhor entrega: errar não tira nada."""
    if str(codigo).strip().lower() == "aq" and _tarefa(codigo) is None:
        return
    r = _conectado().pedir("POST", f"entregas/{str(codigo).strip()}", {"resposta": converter(resposta)}).json()
    # Mensagens curtas ("Correto!") em negrito; as das previsões, longas, em texto normal
    destaque = f"**{r['mensagem']}**" if len(r["mensagem"]) <= 60 else r["mensagem"]
    if r["correta"]:
        _mostrar(f"✅ {destaque} XP desta tarefa: {_xp(r['xp'])} de {_xp(r['xp_maximo'])}.")
    else:
        _mostrar(f"❌ {r['mensagem']}")
        if r["xp"] and not r["ja_concluida"]:
            print(f"XP desta tarefa até agora: {_xp(r['xp'])} de {_xp(r['xp_maximo'])}.")
        if r["ja_concluida"]:
            print(f"Você já tinha acertado esta tarefa. Os seus {_xp(r['xp'])} XP continuam valendo.")
    if r["decisao_liberada"]:
        print("A decisão do clube está liberada na aba Rodada do jogo.")


# ------------------------------------------------------------ modo carreira
def _csv_carreira(nome: str) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(_conectado().pedir("GET", f"carreira/dados/{nome}").content))


def carreira() -> None:
    """Mostra a situação do seu clube: estado, série, caixa e o nível do scouting."""
    c = _conectado().pedir("GET", "carreira").json()
    caixa = f"R$ {c['caixa']:,.0f}".replace(",", ".")
    linhas = [
        f"### Estadual de {c['estado']}, Série {c['divisao']}",
        f"- Caixa: {caixa}",
        f"- Scouting: nível {c['nivel_scouting']} (efetivo {c['nivel_efetivo']}, com a sequência de relatórios)",
        f"- Relatórios seguidos, uma missão após a outra: {c['sequencia']}",
        f"- Contratações acima de R$ {c['limite_sem_analise']:,.0f} exigem relatório com o jogador entre os alvos."
        .replace(",", "."),
    ]
    _mostrar("\n".join(linhas))


def mercado() -> pd.DataFrame:
    """A base de jogadores, um por linha. As colunas dependem do nível do seu scouting."""
    return _csv_carreira("mercado")


def temporadas() -> pd.DataFrame:
    """As estatísticas de cada jogador por temporada. Junte com o mercado pela coluna `id`."""
    return _csv_carreira("temporadas")


def meu_elenco() -> pd.DataFrame:
    """O elenco do seu clube, com valor e salário."""
    return _csv_carreira("elenco")


def scouting(alvos, texto: str) -> None:
    """Envia um relatório de scouting: os ids dos jogadores analisados (até 10) e a sua justificativa."""
    if isinstance(alvos, (int, np.integer)):
        alvos = [alvos]
    lista = [int(a) for a in (alvos.tolist() if hasattr(alvos, "tolist") else alvos)]
    if not lista:
        print("Escreva os ids dos jogadores na lista alvos, por exemplo: alvos = [154, 872, 1203]")
        return
    if str(texto).strip().startswith("Escreva aqui"):
        print("Troque o texto da justificativa pelas suas palavras: por que estes jogadores?")
        return
    r = _conectado().pedir("POST", "carreira/scouting", {"alvos": lista, "texto": str(texto)}).json()
    print(f"Relatório enviado com {len(r['alvos'])} alvo(s). Já dá para contratá-los no jogo, na aba Mercado.")
    print("Envie um relatório antes de cada missão: a sequência rende R$ 100 mil por missão e dados melhores.")


def missao(numero: int) -> None:
    """Troca a missão das próximas chamadas (modo carreira), sem conectar de novo."""
    _conectado().http.headers["X-Missao"] = str(int(numero))
    print(f"Agora as tarefas são da missão {int(numero)}.")

