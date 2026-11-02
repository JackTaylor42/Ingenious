#!/usr/bin/env bash
set -euo pipefail

# All commands use the same environment as the backend.
backend_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
source "$backend_dir/bin/source.sh" "$@"
# A maintenance connection is required before the application database exists.
exec python - "$backend_dir/db/create.sql" <<'PY'
import os
import subprocess
import sys
# Native parsing retains the configured host, port, user, and authentication.
from psycopg.conninfo import conninfo_to_dict, make_conninfo

try:
    dsn = os.environ['DATABASE_DSN']
    # Refuse maintenance databases as application targets.
    database = conninfo_to_dict(dsn).get('dbname')
    if not database or database in ('postgres', 'template0', 'template1'):
        raise ValueError('An application database name is required.')
    maintenance = make_conninfo(dsn, dbname='postgres')
    # The existing SQL file owns schema creation; do not display connection errors.
    result = subprocess.run(['psql', '-X', '--no-password', '--dbname', maintenance,
        '--set=ON_ERROR_STOP=on', '--set=VERBOSITY=sqlstate',
        '--set=database_name=' + database, '--file=' + sys.argv[1]],
        capture_output=True, text=True)
    # Exit status reaches the caller without credential-bearing output.
    print('Database creation succeeded.' if result.returncode == 0 else
          'Database creation failed; psql exit status ' + str(result.returncode))
    raise SystemExit(result.returncode)
# Missing settings or tools must not expose their underlying command details.
except Exception as error:
    print('Database creation failed: ' + type(error).__name__, file=sys.stderr)
    raise SystemExit(1)  # Never append raw exception details or command arguments.
PY
