-- Run explicitly from a maintenance database with -v database_name=chosen_name.
\set ON_ERROR_STOP on
CREATE DATABASE :"database_name";
\connect :database_name

-- Database creation cannot join the transaction; the complete schema can.
BEGIN;
CREATE TYPE enum_position AS ENUM ('Member', 'Executive');
CREATE TYPE enum_visibility AS ENUM ('executives', 'all');
CREATE TYPE enum_status AS ENUM ('incomplete', 'complete');
-- User identity is independent of organization membership and chat activity.
CREATE TABLE users (
    user_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    first_name text NOT NULL,
    last_name text NOT NULL,
    -- Account creation time must be supplied once by its creator.
    sign_up_ts timestamptz NOT NULL
);

-- A leader must exist before organization creation; deleting one is restricted.
CREATE TABLE organizations (
    org_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    org_name varchar NOT NULL,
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
    ON DELETE RESTRICT DEFERRABLE INITIALLY IMMEDIATE;

-- Both leadership paths serialize here before reading the current role.
CREATE FUNCTION check_executive_leader() RETURNS trigger
LANGUAGE plpgsql VOLATILE AS $$
DECLARE
    current_leader integer;
    -- A missing membership must fail the same check as a non-Executive one.
    current_position enum_position;
BEGIN
    SELECT leader_id INTO current_leader FROM organizations
    WHERE org_id = NEW.org_id FOR NO KEY UPDATE;
    -- Deferred events for a deleted organization no longer need validation.
    IF NOT FOUND THEN
        RETURN NULL;
    END IF;

    -- A separate read sees role changes committed while the row lock waited.
    SELECT position INTO current_position FROM belongs
    WHERE user_id = current_leader AND org_id = NEW.org_id;
    IF current_position IS DISTINCT FROM 'Executive'::enum_position THEN
        -- Use a constraint violation without exposing row data in its message.
        RAISE EXCEPTION 'Organization leader must be an Executive member'
            USING ERRCODE = '23514';
    END IF;
    RETURN NULL;
-- AFTER constraint triggers validate state without replacing the changed row.
END;
$$;

-- These named checks can be deferred with the membership FK during creation.
CREATE CONSTRAINT TRIGGER organizations_executive_leader
    AFTER INSERT OR UPDATE OF leader_id ON organizations
    DEFERRABLE INITIALLY IMMEDIATE FOR EACH ROW
    EXECUTE FUNCTION check_executive_leader();
-- Membership changes use the same lock, including changes to a future leader.
CREATE CONSTRAINT TRIGGER belongs_executive_leader
    AFTER INSERT OR UPDATE OF position ON belongs
    DEFERRABLE INITIALLY IMMEDIATE FOR EACH ROW
    EXECUTE FUNCTION check_executive_leader();
-- Requests record parsed API input independently of chat admission and outcome.
CREATE TABLE requests (
    request_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id integer NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    request_api_name text NOT NULL,
    -- Arguments preserve the API input; Messages remains canonical history.
    request_args jsonb NOT NULL,
    request_ts timestamptz NOT NULL
);

-- One row stores one complete native message, never a stream delta.
CREATE TABLE messages (
    message_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    request_id integer NOT NULL REFERENCES requests (request_id) ON DELETE CASCADE,
    message_type text NOT NULL CHECK (message_type IN ('human', 'ai', 'tool')),
    -- Native serialization retains its outer type and all JSON-compatible data.
    message_data jsonb NOT NULL,
    message_ts timestamptz NOT NULL,
    error boolean NOT NULL,
    err_msg text,
    -- Error results may lack an explanation; successful results cannot have one.
    CHECK (error OR err_msg IS NULL)
);

-- A Zoom instance is unique across organizations; reused rooms remain valid.
CREATE TABLE meetings (
    meeting_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    meeting_zoom_uuid text NOT NULL UNIQUE,
    meeting_zoom_number bigint NOT NULL,
    -- Join links and room numbers may recur across separate meeting instances.
    meeting_zoom_link text NOT NULL,
    scheduled_time timestamptz NOT NULL,
    actual_time timestamptz,
    -- Visibility is explicit and independent of any task derived from a meeting.
    meeting_visibility enum_visibility NOT NULL,
    org_id integer NOT NULL REFERENCES organizations (org_id) ON DELETE CASCADE,
    -- Registrant IDs remain historical after account deletion; no user FK.
    user_id integer NOT NULL,
    meeting_registered_time timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Tasks keep stable ownership and visibility; changing state lives in snapshots.
CREATE TABLE tasks (
    task_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    org_id integer NOT NULL REFERENCES organizations (org_id) ON DELETE CASCADE,
    task_visibility enum_visibility NOT NULL
-- The task's current visibility governs every snapshot in its history.
);

-- Snapshot IDs define current task state; timestamps do not determine that order.
CREATE TABLE tasks_history (
    task_history_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    task_id integer NOT NULL REFERENCES tasks (task_id) ON DELETE CASCADE,
    -- Source meeting IDs survive meeting deletion, so no meeting FK is present.
    meeting_id integer,
    task_name text NOT NULL CHECK (btrim(task_name) <> ''),
    status enum_status NOT NULL,
    -- Every snapshot stores complete state, including an optional due date.
    overview text NOT NULL,
    due_date date,
    to_dos text[] NOT NULL DEFAULT ARRAY[]::text[],
    -- Assignee IDs remain historical; runtime code validates and deduplicates them.
    assignees integer[] NOT NULL DEFAULT ARRAY[]::integer[],
    task_history_ts timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    -- NULL permits multiple manual snapshots; a meeting contributes at most one.
    UNIQUE (task_id, meeting_id)
);

-- Filter by user, then order chat messages by message_id alone across requests.
CREATE INDEX requests_user_request_idx ON requests (user_id, request_id);
CREATE INDEX messages_request_message_idx ON messages (request_id, message_id);
-- Latest task state uses the highest history ID, accepting delayed-update limits.
CREATE INDEX tasks_history_task_history_idx ON tasks_history (task_id, task_history_id);
-- A fresh local backend must accept chat without an additional user-provisioning step.
SET CONSTRAINTS ALL DEFERRED;
WITH admin AS (
    INSERT INTO users (first_name, last_name, sign_up_ts)
    VALUES ('ingenious', 'admin', CURRENT_TIMESTAMP)
    -- Generated IDs keep the seed's references tied to the records actually inserted.
    RETURNING user_id
), organization AS (
    INSERT INTO organizations (org_name, leader_id, register_ts)
    SELECT 'Ingenious', user_id, CURRENT_TIMESTAMP FROM admin
    -- Leadership and its required Executive membership are validated at commit.
    RETURNING org_id, leader_id
)
INSERT INTO belongs (user_id, org_id, position)
SELECT leader_id, org_id, 'Executive' FROM organization;
-- The entire schema and dev identity become available in one successful commit.
COMMIT;
