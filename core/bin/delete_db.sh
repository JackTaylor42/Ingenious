#!/usr/bin/env bash
set -euo pipefail

# Deletion uses the same configured database and role as creation.
backend_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
source "$backend_dir/bin/source.sh" "$@"
# Only unquoted keyword values containing no spaces are supported.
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

# Refuse maintenance databases as deletion targets.
case "$database" in
    postgres|template0|template1)
        printf '%s\n' 'Database deletion requires an application database.' >&2
        exit 1
        ;;
esac

# Deletion connects to postgres so it does not hold its own target open.
if psql -X --no-password \
    --host="$host" \
    --port="$port" \
    --username="$username" \
    --dbname=postgres \
    --set="database_name=$database" \
    --file="$backend_dir/db/delete.sql" >/dev/null 2>&1; then
    printf '%s\n' 'Database deletion succeeded.'
else
    status=$?
    printf 'Database deletion failed; psql exit status %s\n' "$status" >&2
    exit "$status"
fi
