#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

printf 'Escolha a carga para executar no PostgreSQL do Docker:\n'
printf '1) Dados iniciais (02_seed.sql)\n'
printf '2) Jogos populares (08_jogos_populares_24.sql)\n'
read -r -p 'Opção: ' opcao

case "$opcao" in
  1) arquivo_sql="$ROOT_DIR/database/02_seed.sql" ;;
  2) arquivo_sql="$ROOT_DIR/database/08_jogos_populares_24.sql" ;;
  *)
    printf 'Opção inválida. Escolha 1 ou 2.\n' >&2
    exit 2
    ;;
esac

docker compose exec -T db sh -c \
  'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  < "$arquivo_sql"

printf 'Carga concluída com sucesso.\n'
