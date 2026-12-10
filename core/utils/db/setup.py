"""Run the explicit PostgreSQL database setup scripts through psql."""

import os
import subprocess
import sys

from psycopg.conninfo import conninfo_to_dict

from utils.common.settings import CORE_DIRECTORY, setting


def main(operation):
    settings = conninfo_to_dict(setting('DATABASE_DSN'))
    database = settings.get('dbname')
    if not database or database in ('postgres', 'template0', 'template1'):
        raise ValueError('An application database name is required.')

    environment = os.environ.copy()
    for key, variable in (('host', 'PGHOST'), ('port', 'PGPORT'), ('user', 'PGUSER'), ('password', 'PGPASSWORD')):
        if key in settings:
            environment[variable] = settings[key]

    completed = subprocess.run(
        ['psql', '-X', '--no-password', '--dbname=postgres', f'--set=database_name={database}',
         '--file', str(CORE_DIRECTORY / 'db' / f'{operation}.sql')],
        env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    label = 'creation' if operation == 'create' else 'deletion'
    if completed.returncode:
        print(f'Database {label} failed; psql exit status {completed.returncode}.', file=sys.stderr)
    else:
        print(f'Database {label} succeeded.')
    return completed.returncode


if __name__ == '__main__':
    operation, = sys.argv[1:]
    if operation not in ('create', 'delete'):
        raise SystemExit('Expected create or delete.')
    try:
        status = main(operation)
    except Exception as error:
        raise SystemExit(f'Database setup failed: {type(error).__name__}.') from None
    raise SystemExit(status)
