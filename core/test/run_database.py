import os
import subprocess
import sys
import uuid
from pathlib import Path

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.common.settings import test_database_dsn


schema = 'integration_check_' + uuid.uuid4().hex
created = False
status = 1
try:
    dsn = test_database_dsn()
    # Keep schema setup identical to the explicit database creation script.
    source = Path('core/db/create.sql').read_text()
    body = source.split('BEGIN;', 1)[1].rsplit('COMMIT;', 1)[0]
    with psycopg.connect(dsn, connect_timeout=3) as connection:
        connection.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(schema)))
        connection.execute(sql.SQL('SET LOCAL search_path TO {}, public').format(sql.Identifier(schema)))
        connection.execute(body)
        connection.execute('SET CONSTRAINTS ALL IMMEDIATE')
    created = True
    print('Temporary test schema: ' + schema, flush=True)
    environment = os.environ.copy()
    environment['TEST_DATABASE_DSN'] = make_conninfo(dsn, options='-csearch_path=' + schema + ',public')
    command = [sys.executable, '-m', 'pytest', '-c', 'core/test/pyproject.toml',
               'core/test', '--database', '--tb=no', '--show-capture=no', '-q', *sys.argv[1:]]
    result = subprocess.run(command, env=environment, capture_output=True, text=True)
    # Captured logs and connection tracebacks may contain credentials.
    print(result.stdout)
    status = result.returncode
except Exception as error:
    print('Database verification could not complete: ' + type(error).__name__)
finally:
    if created:
        try:
            with psycopg.connect(dsn, connect_timeout=3, autocommit=True) as connection:
                connection.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(schema)))
            print('Temporary test schema removed.')
        except Exception as error:
            print('Temporary schema cleanup failed: ' + type(error).__name__)
            status = 1
raise SystemExit(status)
