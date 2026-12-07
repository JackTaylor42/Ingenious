-- Run explicitly from a maintenance database with -v database_name=chosen_name.
\set ON_ERROR_STOP on
CREATE DATABASE :"database_name";
\connect :database_name

-- Database creation cannot join the transaction; the complete schema can.
BEGIN;
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TYPE enum_position AS ENUM ('Member', 'Executive');
CREATE TYPE enum_visibility AS ENUM ('executives', 'all');
CREATE TYPE enum_task_status AS ENUM ('incomplete', 'complete');
CREATE TYPE enum_meeting_file_status AS ENUM ('pending', 'ready', 'error');

-- User accounts, display names, and password hashes.
CREATE TABLE users (
    user_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_name varchar(30) NOT NULL UNIQUE,
    first_name text NOT NULL,
    last_name text NOT NULL,
    password_hash text NOT NULL,
    sign_up_ts timestamptz NOT NULL
);

-- One active session per user, storing a hashed ticket and its validity window.
CREATE TABLE sessions (
    session_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id integer NOT NULL UNIQUE REFERENCES users (user_id) ON DELETE CASCADE,
    ticket text NOT NULL,
    start_time timestamptz NOT NULL,
    end_time timestamptz NOT NULL
);

-- External account credentials per user and issuer; shared accounts use the same token pair.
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

-- Organization names, leaders, and registration times.
CREATE TABLE organizations (
    org_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    org_name varchar NOT NULL UNIQUE,
    -- Leadership must be transferred before the leader account can be deleted.
    leader_id integer NOT NULL REFERENCES users (user_id) ON DELETE RESTRICT,
    register_ts timestamptz NOT NULL
);

-- Organization memberships and stored roles; Leader is derived from organizations.leader_id.
CREATE TABLE belongs (
    user_id integer NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    org_id integer NOT NULL REFERENCES organizations (org_id) ON DELETE CASCADE,
    position enum_position NOT NULL,
    PRIMARY KEY (user_id, org_id)
);

-- The leader must be a member. Defer the existence check to insert the organization before its membership.
-- RESTRICT still prevents deleting an active leader membership immediately.
ALTER TABLE organizations ADD CONSTRAINT organizations_leader_membership
    FOREIGN KEY (leader_id, org_id) REFERENCES belongs (user_id, org_id)
    ON DELETE RESTRICT DEFERRABLE;

-- Complete user-owned chat messages, including tool messages and error results.
CREATE TABLE messages (
    message_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id integer NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    message_type text NOT NULL CHECK (message_type IN ('human', 'ai', 'tool')),
    message_data jsonb NOT NULL,
    message_ts timestamptz NOT NULL,
    error boolean NOT NULL,
    err_msg text,
    -- Error results may lack an explanation; successful results cannot have one.
    CHECK (error OR err_msg IS NULL)
);

-- Registered Zoom meetings, session identifiers, visibility, and processing status.
CREATE TABLE meetings (
    meeting_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    meeting_title text NOT NULL,
    meeting_zoom_uuid text,
    meeting_zoom_number bigint NOT NULL,
    zoom_occurrence_id text,
    meeting_zoom_link text NOT NULL,
    scheduled_time timestamptz NOT NULL,
    actual_time timestamptz,
    transcript_status enum_meeting_file_status NOT NULL DEFAULT 'pending',
    summary_status enum_meeting_file_status NOT NULL DEFAULT 'pending',
    meeting_visibility enum_visibility NOT NULL,
    org_id integer NOT NULL REFERENCES organizations (org_id) ON DELETE CASCADE,
    -- Registrant IDs remain historical after account deletion; no user FK.
    user_id integer NOT NULL,
    meeting_registered_time timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- A Zoom room can have only one pending meeting per organization; completed sessions may reuse it.
CREATE UNIQUE INDEX meetings_pending_org_zoom_number_unique
    ON meetings (org_id, meeting_zoom_number) WHERE actual_time IS NULL;

-- Stable task identities and organization ownership; mutable state lives in tasks_history.
CREATE TABLE tasks (
    task_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    org_id integer NOT NULL REFERENCES organizations (org_id) ON DELETE CASCADE
);

-- Complete task snapshots; the highest history ID defines current state, regardless of timestamp.
CREATE TABLE tasks_history (
    task_history_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    task_id integer NOT NULL REFERENCES tasks (task_id) ON DELETE CASCADE,
    -- Source meeting IDs survive meeting deletion, so no meeting FK is present.
    meeting_id integer,
    -- No user FK: preserve editor identity after account deletion.
    editor integer,
    task_name text NOT NULL CHECK (btrim(task_name) <> ''),
    status enum_task_status NOT NULL,
    -- The latest snapshot supplies visibility for the task and all of its history.
    task_visibility enum_visibility NOT NULL,
    overview text NOT NULL,
    due_date date,
    to_dos text[] NOT NULL DEFAULT ARRAY[]::text[],
    -- No user FKs for historical assignee IDs; the backend validates and deduplicates them.
    assignees integer[] NOT NULL DEFAULT ARRAY[]::integer[],
    task_history_ts timestamptz NOT NULL DEFAULT clock_timestamp(),
    -- A meeting contributes at most one snapshot.
    UNIQUE (task_id, meeting_id),
    -- Exactly one source: a meeting or a manual editor.
    CONSTRAINT tasks_history_source_required CHECK (num_nonnulls(meeting_id, editor) = 1)
);

-- Search passages keep original source ranges rather than copies of the source text.
CREATE TABLE meeting_chunks (
    meeting_id integer NOT NULL REFERENCES meetings (meeting_id) ON DELETE CASCADE,
    chunk_id integer GENERATED ALWAYS AS IDENTITY,
    heading text,
    subheading text,
    start_index integer NOT NULL CHECK (start_index >= 0),
    end_index integer NOT NULL CHECK (end_index > start_index),
    embedding vector(384) NOT NULL,
    PRIMARY KEY (meeting_id, chunk_id)
);

CREATE TABLE task_chunks (
    task_history_id integer NOT NULL REFERENCES tasks_history (task_history_id) ON DELETE CASCADE,
    chunk_id integer GENERATED ALWAYS AS IDENTITY,
    start_index integer NOT NULL CHECK (start_index >= 0),
    end_index integer NOT NULL CHECK (end_index > start_index),
    embedding vector(384) NOT NULL,
    PRIMARY KEY (task_history_id, chunk_id),
    UNIQUE (task_history_id, start_index, end_index)
);

-- Speed up searching.
CREATE INDEX messages_user_message_idx ON messages (user_id, message_id);
CREATE INDEX tasks_history_task_history_idx ON tasks_history (task_id, task_history_id);

-- Seed the admin organization; its leader is stored as Executive and exposed as Leader.
SET CONSTRAINTS organizations_leader_membership DEFERRED;
WITH admin AS (
    INSERT INTO users (user_name, first_name, last_name, password_hash, sign_up_ts)
    VALUES ('admin', 'ingenious', 'admin', 'scrypt$131072$8$1$07256a2e90f3ba6542f2652fc2af50f1$3016ef1f8374bf5009bd0b2c8744ead9f2d109d98c33a22572e47c1a5c2624d9211711873552f10247dca1561d8204b6ea2c402bd8583ec02064f62fee2eae0d', CURRENT_TIMESTAMP)
    RETURNING user_id
), organization AS (
    INSERT INTO organizations (org_name, leader_id, register_ts)
    SELECT 'ingenious', user_id, CURRENT_TIMESTAMP FROM admin
    RETURNING org_id, leader_id
)
INSERT INTO belongs (user_id, org_id, position)
SELECT leader_id, org_id, 'Executive' FROM organization;
COMMIT;
