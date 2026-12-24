"""Catálogo de módulos (o conteúdo das missões). Títulos para a interface: modulos.<id> em pt-BR.json.

Um módulo com conteúdo tem a pasta app/modulos/<id com _>/, com modulo.yaml (textos, dicas e regras
de correção) e gerador.py (dados e gabaritos). Veja "Criar módulos e variações" no README-DEV.md.
"""

from dataclasses import dataclass
from functools import lru_cache
from importlib import import_module
from pathlib import Path
from types import ModuleType

import yaml

# Na ordem das missões 2 a 14 (a missão 1 é a abertura; a 15, a festa da torcida)
MODULOS = (
    "limpeza-1",
    "limpeza-2",
    "visualizacao",
    "correlacao",
    "atributos",
    "regressao-linear",
    "regressao-logistica",
    "knn",
    "arvore",
    "random-forest",
    "agrupamento",
    "pycaret",
    "extra",
)
PASTA = Path(__file__).parent


@dataclass(frozen=True)
class Modulo:
    id: str
    notebook: str
    tabelas: dict[str, dict]
    variacoes: dict[str, dict]
    gerador: ModuleType

    def da_tarefa(self, codigo: str) -> list[str]:
        return [v for v, dados in self.variacoes.items() if dados["tarefa"] == codigo]

    @property
    def tarefas(self) -> list[str]:
        return sorted({v["tarefa"] for v in self.variacoes.values()})


def _pasta(modulo_id: str) -> Path:
    return PASTA / modulo_id.replace("-", "_")


def disponivel(modulo_id: str) -> bool:
    return modulo_id in ("abertura", *MODULOS) and (_pasta(modulo_id) / "modulo.yaml").exists()


@lru_cache
def carregar(modulo_id: str) -> Modulo:
    dados = yaml.safe_load((_pasta(modulo_id) / "modulo.yaml").read_text(encoding="utf-8"))
    return Modulo(id=modulo_id, gerador=import_module(f"app.modulos.{modulo_id.replace('-', '_')}.gerador"), **dados)
