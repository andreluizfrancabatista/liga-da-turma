"""Estatísticas anônimas de uso no Umami, enviadas pelo servidor.

Só para o que acontece fora do navegador (envios do Colab). Nunca vai dado pessoal: só o nome do evento e
números ou códigos do conteúdo (módulo, tarefa). O IP de quem enviou não é repassado: o Umami vê só o
servidor. Sem UMAMI_WEBSITE_ID no .env, nada é enviado.
"""

import json
import logging
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from app.config import obter_config

registro = logging.getLogger("liga")
_fila = ThreadPoolExecutor(max_workers=1, thread_name_prefix="estatisticas")
# O Umami descarta eventos de robôs pelo agente; este é o de um navegador comum
AGENTE = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def _enviar(corpo: dict) -> None:
    config = obter_config()
    pedido = urllib.request.Request(
        f"{config.umami_url}/api/send",
        data=json.dumps(corpo).encode(),
        headers={"User-Agent": AGENTE, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(pedido, timeout=4):  # noqa: S310 (endereço fixo da configuração)
            pass
    except OSError as erro:
        registro.info("estatísticas: envio falhou (%s)", type(erro).__name__)


def registrar(nome: str, dados: dict[str, str | int]) -> None:
    """Envia em segundo plano: uma falha ou demora do Umami nunca atrasa a resposta ao aluno."""
    config = obter_config()
    if not config.umami_website_id:
        return
    corpo = {
        "type": "event",
        "payload": {
            "website": config.umami_website_id,
            "hostname": config.umami_dominio,
            "url": f"{config.caminho_base}/colab",
            "language": "pt-BR",
            "name": nome,
            "data": dados,
        },
    }
    _fila.submit(_enviar, corpo)
