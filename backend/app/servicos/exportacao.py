import csv
import io
from zoneinfo import ZoneInfo

from app.modelos import Liga
from app.servicos.ligas import alunos

FUSO = ZoneInfo("America/Sao_Paulo")


def _seguro(valor: object) -> str:
    """Evita que um nome começando com = + - @ vire fórmula ao abrir o CSV numa planilha."""
    texto = "" if valor is None else str(valor)
    return "'" + texto if texto[:1] in ("=", "+", "-", "@", "\t", "\r") else texto


def csv_alunos(liga: Liga) -> bytes:
    """UTF-8 com BOM e ponto e vírgula: abre direto no Excel e no LibreOffice em português."""
    saida = io.StringIO()
    escritor = csv.writer(saida, delimiter=";", lineterminator="\r\n")
    escritor.writerow(["nome", "clube", "entrou_em", "ultimo_acesso_em"])
    for a in sorted(alunos(liga), key=lambda a: a.nome.casefold()):
        datas = [d.astimezone(FUSO).strftime("%Y-%m-%d %H:%M") if d else "" for d in (a.entrou_em, a.ultimo_acesso_em)]
        escritor.writerow([_seguro(v) for v in (a.nome, a.clube.nome, *datas)])
    return saida.getvalue().encode("utf-8-sig")
