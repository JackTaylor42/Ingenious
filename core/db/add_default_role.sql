-- Run once against an existing custom-role application database.
\set ON_ERROR_STOP on
BEGIN;
ALTER TABLE organizations ADD COLUMN default_role_id integer;

-- Every existing organization has its own Guest role at ID 2.
UPDATE organizations SET default_role_id = 2;

ALTER TABLE organizations ALTER COLUMN default_role_id SET NOT NULL,
    ADD CONSTRAINT organizations_default_role_fkey
    FOREIGN KEY (org_id, default_role_id) REFERENCES roles (org_id, role_id)
    DEFERRABLE INITIALLY DEFERRED;
COMMIT;
