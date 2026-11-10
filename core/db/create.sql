-- Run explicitly from a maintenance database with -v database_name=chosen_name.
\set ON_ERROR_STOP on
CREATE DATABASE :"database_name";
\connect :database_name

-- Database creation cannot join the transaction; the complete schema can.
BEGIN;
CREATE TYPE enum_position AS ENUM ('Member', 'Executive');
CREATE TYPE enum_visibility AS ENUM ('executives', 'all');
CREATE TYPE enum_task_status AS ENUM ('incomplete', 'complete');
-- File availability is separate from task completion and shared by both artifacts.
CREATE TYPE enum_meeting_file_status AS ENUM ('pending', 'ready', 'error');
-- User identity is independent of organization membership and chat activity.
CREATE TABLE users (
    user_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_name varchar(30) NOT NULL UNIQUE,
    first_name text NOT NULL,
    last_name text NOT NULL,
    password_hash text NOT NULL,
    -- Account creation time must be supplied once by its creator.
    sign_up_ts timestamptz NOT NULL
);

CREATE TABLE sessions (
    session_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id integer NOT NULL UNIQUE REFERENCES users (user_id) ON DELETE CASCADE,
    ticket text NOT NULL,
    start_time timestamptz NOT NULL,
    end_time timestamptz NOT NULL
);

-- Shared identities retain one current token pair across explicitly connected users.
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

-- A leader must exist before organization creation; deleting one is restricted.
CREATE TABLE organizations (
    org_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    org_name varchar NOT NULL UNIQUE,
    leader_id integer NOT NULL REFERENCES users (user_id) ON DELETE RESTRICT,
    -- Organization creation remains explicit SQL, outside the chat API.
    register_ts timestamptz NOT NULL
);

-- Positions belong to each membership, so one user may hold different roles.
CREATE TABLE belongs (
    user_id integer NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    org_id integer NOT NULL REFERENCES organizations (org_id) ON DELETE CASCADE,
    position enum_position NOT NULL,
    -- The same membership cannot be recorded twice.
    PRIMARY KEY (user_id, org_id)
);

-- Deferral permits organization creation without a placeholder leader.
ALTER TABLE organizations ADD CONSTRAINT organizations_leader_membership
    FOREIGN KEY (leader_id, org_id) REFERENCES belongs (user_id, org_id)
    ON DELETE RESTRICT DEFERRABLE;

-- DEPRECATED: Requests record parsed API input independently of chat admission and outcome.
-- DEPRECATED: Arguments preserve the API input; Messages remains canonical history.
-- One row stores one complete native message, never a stream delta.
CREATE TABLE messages (
    message_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id integer NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    message_type text NOT NULL CHECK (message_type IN ('human', 'ai', 'tool')),
    -- Native serialization retains its outer type and all JSON-compatible data.
    message_data jsonb NOT NULL,
    message_ts timestamptz NOT NULL,
    error boolean NOT NULL,
    err_msg text,
    -- Error results may lack an explanation; successful results cannot have one.
    CHECK (error OR err_msg IS NULL)
);

-- DEPRECATED: A Zoom instance is unique across organizations; reused rooms remain valid.
CREATE TABLE meetings (
    meeting_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    meeting_title text NOT NULL,
    -- Zoom instance identity remains independent of the supplied title.
    meeting_zoom_uuid text,
    meeting_zoom_number bigint NOT NULL,
    api_meeting_id bigint NOT NULL,
    zoom_occurrence_id text,
    -- Join links and room numbers may recur across separate meeting instances.
    meeting_zoom_link text NOT NULL,
    scheduled_time timestamptz NOT NULL,
    actual_time timestamptz,
    -- Artifact readiness is tracked independently while files are being produced.
    transcript_status enum_meeting_file_status NOT NULL DEFAULT 'pending',
    summary_status enum_meeting_file_status NOT NULL DEFAULT 'pending',
    -- Visibility is explicit and independent of any task derived from a meeting.
    meeting_visibility enum_visibility NOT NULL,
    org_id integer NOT NULL REFERENCES organizations (org_id) ON DELETE CASCADE,
    -- Registrant IDs remain historical after account deletion; no user FK.
    user_id integer NOT NULL,
    meeting_registered_time timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX meetings_pending_org_zoom_number_unique
    ON meetings (org_id, meeting_zoom_number) WHERE actual_time IS NULL;

-- DEPRECATED: Tasks keep stable ownership and visibility; changing state lives in snapshots.
-- Stable task ownership survives revisions, including changes in visibility.
CREATE TABLE tasks (
    task_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    org_id integer NOT NULL REFERENCES organizations (org_id) ON DELETE CASCADE
-- The task's current visibility governs every snapshot in its history.
);

-- Snapshot IDs define current task state; timestamps do not determine that order.
CREATE TABLE tasks_history (
    task_history_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    task_id integer NOT NULL REFERENCES tasks (task_id) ON DELETE CASCADE,
    -- Source meeting IDs survive meeting deletion, so no meeting FK is present.
    meeting_id integer,
    -- Editor IDs likewise preserve authorship after the user's account is deleted.
    editor integer,
    task_name text NOT NULL CHECK (btrim(task_name) <> ''),
    status enum_task_status NOT NULL,
    -- The latest snapshot supplies visibility for the task and all of its history.
    task_visibility enum_visibility NOT NULL,
    -- Every snapshot stores complete state, including an optional due date.
    overview text NOT NULL,
    due_date date,
    to_dos text[] NOT NULL DEFAULT ARRAY[]::text[],
    -- Assignee IDs remain historical; runtime code validates and deduplicates them.
    assignees integer[] NOT NULL DEFAULT ARRAY[]::integer[],
    -- Lock waits must not move a manual edit's timestamp back to transaction start.
    task_history_ts timestamptz NOT NULL DEFAULT clock_timestamp(),
    -- NULL permits multiple manual snapshots; a meeting contributes at most one.
    UNIQUE (task_id, meeting_id),
    -- Every snapshot needs meeting evidence or an identified manual editor.
    -- A snapshot cannot combine meeting provenance with manual authorship.
    CONSTRAINT tasks_history_source_required CHECK (num_nonnulls(meeting_id, editor) = 1)
);

-- DEPRECATED: Filter by user, then order chat messages by message_id alone across requests.
CREATE INDEX messages_user_message_idx ON messages (user_id, message_id);
-- Latest task state uses the highest history ID, accepting delayed-update limits.
CREATE INDEX tasks_history_task_history_idx ON tasks_history (task_id, task_history_id);

-- Add the administration account.
SET CONSTRAINTS organizations_leader_membership DEFERRED;
WITH admin AS (
    INSERT INTO users (user_name, first_name, last_name, password_hash, sign_up_ts)
    VALUES ('admin', 'ingenious', 'admin', 'scrypt$131072$8$1$07256a2e90f3ba6542f2652fc2af50f1$3016ef1f8374bf5009bd0b2c8744ead9f2d109d98c33a22572e47c1a5c2624d9211711873552f10247dca1561d8204b6ea2c402bd8583ec02064f62fee2eae0d', CURRENT_TIMESTAMP)
    -- Generated IDs keep the seed's references tied to the records actually inserted.
    RETURNING user_id
), organization AS (
    INSERT INTO organizations (org_name, leader_id, register_ts)
    SELECT 'ingenious', user_id, CURRENT_TIMESTAMP FROM admin
    -- Membership existence is validated at commit; the seed supplies the Executive position.
    RETURNING org_id, leader_id
)
INSERT INTO belongs (user_id, org_id, position)
SELECT leader_id, org_id, 'Executive' FROM organization;
-- The entire schema and dev identity become available in one successful commit.
COMMIT;
