"""Configurações lidas das variáveis de ambiente (arquivo .env na VPS)."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings


class Config(BaseSettings):
    ambiente: str = "producao"
    database_url: str
    # Assina os tokens do Colab e os identificadores do limite de taxa. Trocar esta
    # chave invalida todos os tokens do Colab.
    chave_secreta: str = Field(min_length=32)
    cookie_seguro: bool = True
    horas_sessao: int = 12
    caminho_base: str = "/liga-da-turma"
    # Ligas arquivadas há mais dias que isto são excluídas automaticamente, com tudo o que contêm
    retencao_arquivadas_dias: int = Field(default=365, ge=30)
    # Estatísticas anônimas no Umami. Vazio desliga tudo (site e servidor).
    umami_website_id: str = ""
    umami_url: str = "https://stats.andrebatista.dev.br"
    umami_dominio: str = "andrebatista.dev.br"

    @property
    def prefixo_api(self) -> str:
        return f"{self.caminho_base}/api/v1"


@lru_cache
def obter_config() -> Config:
    return Config()
