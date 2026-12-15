#!/usr/bin/env bash
# Restaura um backup num banco temporário, conta as linhas e o apaga. Não toca no banco do jogo.
# Uso: deploy/testar-restauracao.sh arquivo.dump
set -euo pipefail
arquivo="$(realpath "${1:?informe o arquivo .dump}")"
cd "$(dirname "$0")/.."

temporario=liga_teste_restauracao
limpar() { docker compose exec -T banco dropdb -U liga --if-exists "$temporario"; }
trap limpar EXIT
limpar
docker compose exec -T banco createdb -U liga "$temporario"
docker compose exec -T banco pg_restore -U liga -d "$temporario" --exit-on-error < "$arquivo"
docker compose exec -T banco psql -U liga -d "$temporario" -c \
  "SELECT (SELECT count(*) FROM professor) AS professores, (SELECT count(*) FROM liga) AS ligas, (SELECT count(*) FROM aluno) AS alunos"
echo "O backup pode ser restaurado."
