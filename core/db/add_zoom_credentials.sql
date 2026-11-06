\set ON_ERROR_STOP on
BEGIN;
CREATE TABLE credentials (
    user_id integer NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    issuer text NOT NULL,
    issuer_user_id text NOT NULL,
    access_token text NOT NULL,
    refresh_token text NOT NULL,
    access_token_expires_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (user_id, issuer)
);
CREATE INDEX credentials_issuer_user_idx ON credentials (issuer, issuer_user_id);
COMMIT;
