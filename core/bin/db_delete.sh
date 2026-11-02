#!/usr/bin/env bash
set -euo pipefail

# Deletion uses the same configured database and role as creation.
backend_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
source "$backend_dir/bin/source.sh" "$@"
# Deletion connects to postgres so it does not hold its own target open.
exec python - "$backend_dir/db/delete.sql" <<'PY'
import os
import subprocess
import sys
# Native parsing retains the configured host, port, user, and authentication.
from psycopg.conninfo import conninfo_to_dict, make_conninfo

try:
    dsn = os.environ['DATABASE_DSN']
    # Refuse maintenance databases as deletion targets.
    database = conninfo_to_dict(dsn).get('dbname')
    if not database or database in ('postgres', 'template0', 'template1'):
        raise ValueError('An application database name is required.')
    maintenance = make_conninfo(dsn, dbname='postgres')
    # The existing SQL file rejects active connections; it does not terminate them.
    result = subprocess.run(['psql', '-X', '--no-password', '--dbname', maintenance,
        '--set=ON_ERROR_STOP=on', '--set=VERBOSITY=sqlstate',
        '--set=database_name=' + database, '--file=' + sys.argv[1]],
        capture_output=True, text=True)
    # Exit status reaches the caller without credential-bearing output.
    print('Database deletion succeeded.' if result.returncode == 0 else
          'Database deletion failed; psql exit status ' + str(result.returncode))
    raise SystemExit(result.returncode)
# Missing settings or tools must not expose their underlying command details.
except Exception as error:
    print('Database deletion failed: ' + type(error).__name__, file=sys.stderr)
    raise SystemExit(1)  # Never append raw exception details or command arguments.
PY
