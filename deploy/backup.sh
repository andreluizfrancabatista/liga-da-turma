#!/usr/bin/env bash
# Cópia do banco, com verificação e limpeza das antigas.
# Uso: deploy/backup.sh [pasta]   (padrão: /var/backups/liga-da-turma; guarda 14 dias)
set -euo pipefail
umask 077   # os arquivos têm nomes de alunos: só o dono lê
cd "$(dirname "$0")/.."

pasta="${1:-/var/backups/liga-da-turma}"
dias="${DIAS_BACKUP:-14}"
mkdir -p "$pasta"
arquivo="$pasta/liga-$(date +%Y%m%d-%H%M%S).dump"
trap 'rm -f "$arquivo.parcial"' EXIT

docker compose exec -T banco pg_dump -U liga -d liga --format=custom > "$arquivo.parcial"
# Um arquivo cortado ou vazio falha aqui, antes de apagar qualquer cópia antiga
docker compose exec -T banco pg_restore --list < "$arquivo.parcial" > /dev/null
mv "$arquivo.parcial" "$arquivo"

find "$pasta" -name 'liga-*.dump' -mtime "+$dias" -delete
echo "Backup pronto: $arquivo ($(du -h "$arquivo" | cut -f1))"
