#!/usr/bin/env bash
set -euo pipefail

# All commands use the same environment as the backend.
backend_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
source "$backend_dir/bin/source.sh" "$@"
# Only simple, unquoted dbname values in keyword connection strings are supported.
# Other extracted values must also be unquoted and contain no spaces.
read -r -a settings <<< "$DATABASE_DSN"
for setting in "${settings[@]}"; do
    case "$setting" in
        host=*) host="${setting#*=}" ;;
        port=*) port="${setting#*=}" ;;
        dbname=*) database="${setting#*=}" ;;
        user=*) username="${setting#*=}" ;;
        password=*) export PGPASSWORD="${setting#*=}" ;;
    esac
done

# A maintenance connection is required before the application database exists.
if psql -X --no-password \
    --host="$host" \
    --port="$port" \
    --username="$username" \
    --dbname=postgres \
    --set="database_name=$database" \
    --file="$backend_dir/db/create.sql" >/dev/null 2>&1; then
    printf '%s\n' 'Database creation succeeded.'
else
    status=$?
    printf 'Database creation failed; psql exit status %s\n' "$status" >&2
    exit "$status"
fi
