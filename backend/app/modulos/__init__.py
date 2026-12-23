"""Catálogo de módulos. Títulos e decisões resumidas para a interface: modulos.<id> em pt-BR.json.

Um módulo com conteúdo tem a pasta app/modulos/<id com _>/, com modulo.yaml (textos, dicas e regras
de correção) e gerador.py (dados e gabaritos). Veja "Criar módulos e variações" no README-DEV.md.
"""

from dataclasses import dataclass
from functools import lru_cache
from importlib import import_module
from pathlib import Path
from types import ModuleType

import yaml

# Na ordem sugerida, com o XP padrão de cada um (o professor edita por liga)
XP_PADRAO = {
    "limpeza-1": 60,
    "limpeza-2": 70,
    "visualizacao": 70,
    "correlacao": 80,
    "atributos": 100,
    "regressao-linear": 120,
    "regressao-logistica": 140,
    "knn": 140,
    "arvore": 140,
    "random-forest": 160,
    "agrupamento": 140,
    "pycaret": 120,
    "extra": 120,
}
MODULOS = tuple(XP_PADRAO)
PASTA = Path(__file__).parent


@dataclass(frozen=True)
class Modulo:
    id: str
    notebook: str
    tabelas: dict[str, dict]
    variacoes: dict[str, dict]
    decisao: dict
    gerador: ModuleType
    # True quando os dados do módulo já vêm sujos: a opção "incluir sujeira" não acrescenta nada
    ja_vem_sujo: bool = False
    # False quando as respostas dependem da ordem das linhas (validação cruzada, árvores, K-means): a sujeira
    # embaralha a tabela e mudaria a resposta certa
    aceita_sujeira: bool = True

    def da_tarefa(self, codigo: str) -> list[str]:
        return [v for v, dados in self.variacoes.items() if dados["tarefa"] == codigo]

    @property
    def tarefas(self) -> list[str]:
        return sorted({v["tarefa"] for v in self.variacoes.values()})


def _pasta(modulo_id: str) -> Path:
    return PASTA / modulo_id.replace("-", "_")


# Só existem no modo carreira (missões 1 e 15): não aparecem na lista de módulos do professor
MODULOS_CARREIRA = ("abertura",)


def disponivel(modulo_id: str) -> bool:
    return modulo_id in MODULOS + MODULOS_CARREIRA and (_pasta(modulo_id) / "modulo.yaml").exists()


@lru_cache
def carregar(modulo_id: str) -> Modulo:
    dados = yaml.safe_load((_pasta(modulo_id) / "modulo.yaml").read_text(encoding="utf-8"))
    return Modulo(id=modulo_id, gerador=import_module(f"app.modulos.{modulo_id.replace('-', '_')}.gerador"), **dados)


def sugerido(vezes: dict[str, int]) -> str | None:
    """O primeiro da ordem, com conteúdo, que a liga ainda não rodou. É só um destaque na tela."""
    return next((m for m in MODULOS if not vezes.get(m) and disponivel(m)), None)
