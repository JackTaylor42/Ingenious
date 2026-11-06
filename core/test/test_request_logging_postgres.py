from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest

from test_postgres import postgres

pytestmark = [pytest.mark.database, pytest.mark.integration]


@pytest.mark.parametrize('api', ['chat', 'tasks/read'])
async def test_existing_history_conversion_preserves_rows_or_rejects_nonchat(postgres, api):
    p = postgres
    async with p.pool.connection() as connection:
        schema = (await (await connection.execute('SELECT current_schema() AS name')).fetchone())['name']
        assert schema.startswith('integration_check_')
        async with connection.transaction(force_rollback=True):
            await connection.execute('''
                CREATE TABLE requests (
                    request_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                    user_id integer NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
                    request_api_name text NOT NULL,
                    request_args jsonb NOT NULL,
                    request_ts timestamptz NOT NULL
                );
                CREATE INDEX requests_user_request_idx ON requests (user_id, request_id);
                ALTER TABLE messages DROP COLUMN user_id;
                ALTER TABLE messages ADD COLUMN request_id integer NOT NULL
                    REFERENCES requests (request_id) ON DELETE CASCADE;
                CREATE INDEX messages_request_message_idx ON messages (request_id, message_id);
            ''')
            request = (await (await connection.execute(
                'INSERT INTO requests (user_id, request_api_name, request_args, request_ts) '
                'VALUES (%s, %s, %s, %s) RETURNING request_id',
                (p.user, api, '{}', datetime.now(UTC)))).fetchone())['request_id']
            payload = '{"type":"human","data":{"content":"' + uuid4().hex + '","id":"41"}}'
            row = await (await connection.execute(
                'INSERT INTO messages (request_id,message_type,message_data,message_ts,error) '
                "VALUES (%s,'human',%s,%s,false) RETURNING *",
                (request, payload, datetime.now(UTC)))).fetchone()
            conversion = (Path(__file__).resolve().parents[1]/'db/convert_request_logging.sql').read_text()
            conversion = conversion.split('BEGIN;', 1)[1].rsplit('COMMIT;', 1)[0]
            if api != 'chat':
                with pytest.raises(psycopg.errors.RaiseException):
                    async with connection.transaction():
                        await connection.execute(conversion)
                assert await (await connection.execute('SELECT * FROM messages')).fetchone() == row
                assert await (await connection.execute('SELECT request_id FROM requests')).fetchone()
                return
            await connection.execute(conversion)
            converted = await (await connection.execute('SELECT * FROM messages')).fetchone()
            assert converted == {key: value for key, value in row.items() if key != 'request_id'} | {'user_id': p.user}
            assert (await (await connection.execute("SELECT to_regclass('requests') AS name")).fetchone())['name'] is None
            saved = await (await connection.execute(
                'INSERT INTO messages (user_id,message_type,message_data,message_ts,error) '
                "VALUES (%s,'human',%s,%s,false) RETURNING message_id",
                (p.user, payload, datetime.now(UTC)))).fetchone()
            assert saved['message_id'] > row['message_id']
