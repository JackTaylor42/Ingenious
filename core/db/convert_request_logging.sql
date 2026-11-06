\set ON_ERROR_STOP on
BEGIN;
LOCK TABLE messages, requests IN ACCESS EXCLUSIVE MODE;
DO $$
DECLARE
    messages_count bigint;
    owners_count bigint;
BEGIN
    IF EXISTS (
        SELECT 1 FROM messages
        LEFT JOIN requests USING (request_id)
        LEFT JOIN users ON users.user_id = requests.user_id
        WHERE requests.request_id IS NULL OR users.user_id IS NULL
            OR requests.request_api_name <> 'chat'
    ) THEN
        RAISE EXCEPTION 'Message ownership must be resolved before conversion.';
    END IF;
    SELECT count(*) INTO messages_count FROM messages;
    ALTER TABLE messages ADD COLUMN user_id integer;
    UPDATE messages SET user_id = requests.user_id
        FROM requests WHERE messages.request_id = requests.request_id;
    GET DIAGNOSTICS owners_count = ROW_COUNT;
    IF owners_count <> messages_count OR EXISTS (
        SELECT 1 FROM messages JOIN requests USING (request_id)
        WHERE messages.user_id IS DISTINCT FROM requests.user_id
    ) THEN
        RAISE EXCEPTION 'Message ownership conversion did not preserve every owner.';
    END IF;
END $$;
ALTER TABLE messages ALTER COLUMN user_id SET NOT NULL;
ALTER TABLE messages ADD CONSTRAINT messages_user_id_fkey
    FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE;
CREATE INDEX messages_user_message_idx ON messages (user_id, message_id);
ALTER TABLE messages DROP COLUMN request_id;
DROP TABLE requests;
COMMIT;
