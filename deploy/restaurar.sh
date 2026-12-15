#!/usr/bin/env bash
# SUBSTITUI o banco do jogo pelo conteúdo de um backup. Antes, faz uma cópia do estado atual.
# Uso: deploy/restaurar.sh arquivo.dump
set -euo pipefail
arquivo="$(realpath "${1:?informe o arquivo .dump}")"
cd "$(dirname "$0")/.."

docker compose exec -T banco pg_restore --list < "$arquivo" > /dev/null
read -r -p "Todos os dados atuais serão substituídos por $(basename "$arquivo"). Digite RESTAURAR: " resposta
[ "$resposta" = "RESTAURAR" ] || { echo "Cancelado. Nada foi alterado."; exit 1; }

deploy/backup.sh
docker compose stop api
# Primeiro converte o backup inteiro em SQL; depois aplica em uma só transação.
# Se qualquer passo falhar, o banco atual continua como estava.
docker compose exec -T banco sh -c '
  set -e
  trap "rm -f /tmp/restaurar.sql" EXIT
  echo "DROP SCHEMA public CASCADE; CREATE SCHEMA public AUTHORIZATION pg_database_owner;" > /tmp/restaurar.sql
  pg_restore --no-owner -f - >> /tmp/restaurar.sql
  psql -U liga -d liga --single-transaction -v ON_ERROR_STOP=1 -q -o /dev/null -f /tmp/restaurar.sql' < "$arquivo" \
  || { docker compose start api; echo "A restauração falhou. O banco anterior foi mantido."; exit 1; }
# Ao iniciar, a API aplica as migrações que faltarem em backups antigos
docker compose start api
echo "Banco restaurado."
