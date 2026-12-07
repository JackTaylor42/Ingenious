# Account and session design decisions

## Scope and status

- This document records the agreed account creation, login, logout, and session rules in plain language.
- Account creation, login, logout, password hashing, and bearer-session validation are implemented. This document records their current behavior; further changes still require a user request.
- These decisions replace the earlier prototype rule that frontend requests only needed an existing user ID.
- Session authentication proves which account is calling. Organization membership, roles, and visibility still follow the existing rules and current database records.

## Account creation

- Use POST /users/create.
- Account creation requires no existing user ID or session ticket.
- The request contains an args object with user_name, first_name, last_name, and password.
- Return HTTP 201 with the new user_id after creating the account.
- Reject an existing normalized username with HTTP 409 and detail `Username already exists.`. Lowercasing makes differently capitalized versions of the same username duplicates. Preserve the existing account, password, names, and session; never overwrite them during signup.
- Creating an account does not log the user in. The frontend must make a separate login request.
- Keep the existing lowercase storage rules for usernames, first names, and last names, and the existing username uniqueness and length rules.
- For creation and login, require user_name to be a string without whitespace and check its 30-character limit after lowercasing. Missing or non-string usernames return 422 before lookup. First and last names must be strings when creating an account. Existing rules permit empty usernames and empty first/last names; this design adds no nonblank requirement.

## Passwords

- The users table contains required password_hash text.
- Passwords must contain 8–20 characters, inclusive.
- Passwords must contain no whitespace, including spaces, tabs, and newlines.
- Passwords remain case-sensitive. Do not trim or lowercase them.
- Use Python's standard-library hashlib.scrypt to hash passwords with a separate random salt for each account.
- Store the salt and the information needed to verify the password alongside its hash in password_hash.
- Encode the password as UTF-8 without changing its characters. Use a random 16-byte salt, scrypt settings n = 131072, r = 8, p = 1, a 64-byte derived hash, and a 256 MiB memory allowance.
- Store the result as `scrypt$131072$8$1$<salt_hex>$<hash_hex>`. The dollar signs separate six fields, explained below.
- Login checks the submitted password against the stored hash.
- Special handling for malformed stored hashes is outside this design.
- The seeded admin account uses the password already approved in this conversation. Store only its salted hash in database setup, not the plaintext password.

### Stored password fields

| Field | Meaning |
| --- | --- |
| scrypt | Identifies the password-hashing algorithm. |
| 131072 | The n work setting. It controls the main computation and memory cost. |
| 8 | The r block-size setting. It also affects memory and computation cost. |
| 1 | The p parallelization setting: one independent unit of work. It does not create an application thread. |
| salt_hex | The account's random 16-byte salt, written as 32 lowercase hexadecimal characters. It makes separately generated hashes differ even for identical passwords. The salt is stored with the hash and is not a secret. |
| hash_hex | The 64-byte result of hashing the UTF-8 password with those settings and salt, written as 128 lowercase hexadecimal characters. Login recomputes and compares this value. |

- UTF-8 encoding, the 64-byte result length, and the 256 MiB memory allowance are fixed implementation settings rather than extra serialized fields. The memory allowance is a calculation limit, not a claim that every calculation uses all 256 MiB.

## Session storage

- The sessions table contains session_id, user_id, ticket, start_time, and end_time.
- session_id is the primary key identifying a session row.
- user_id refers to the users table and is unique in sessions. Each user can have at most one session row.
- Deleting a user also deletes that user's session row.
- ticket stores only the hash of the session ticket.
- start_time records the most recent successful login time.
- end_time records the time when that session expires.
- Store both times as timestamps with timezone information.
- Keep session_id unchanged when a later login replaces an existing session.

## Login

- Use POST /users/login.
- Login requires no existing session ticket.
- The request contains an args object with user_name and password.
- After successful password verification, generate a new random session ticket.
- Return user_id, the plaintext ticket, and end_time to the frontend.
- Store a SHA-256 hash of the ticket in sessions. The frontend uses the plaintext ticket in later requests.
- Insert the user's session if none exists. If that user already has a session, update the existing row using ON CONFLICT rather than deleting and inserting it.
- Set start_time to the login time and end_time to one hour after that time.
- On a replacement login, update the ticket and both times while retaining session_id.
- Logging in as the same user on another device invalidates the previous ticket.
- Logging in again as the same user also replaces the previous ticket, even on the same device.
- Logging in as a different user on the same device leaves the original user's database session unchanged.
- Return HTTP 401 for invalid login credentials, with a controlled explanation.

## Protected frontend requests

- Every API called by the frontend requires a session ticket except account creation and login. This includes chat, account deletion, organization, meeting, task, and frontend Zoom APIs.
- The frontend sends the ticket through the Authorization header using the Bearer scheme.
- Protected requests retain the existing user_id and args request body. The user_id must match the account owning the supplied ticket.
- For protected APIs other than logout, use shared ticket validation and refresh near the beginning of the input parser before endpoint-specific processing. Logout uses the envelope-only parser and validates and deletes in its handler.
- Hash the submitted ticket, lock the session by user_id, and compare its stored ticket hash.
- Authentication means checking that the submitted ticket matches the account's stored session and has not expired.
- After obtaining the matching session row lock, capture the current UTC time for authentication. Compare end_time against that time, not parser-entry time or body-upload start time.
- A session is expired when end_time is at or before authentication time. Entering the parser before expiry does not reserve access while uploading the body or waiting for the database.
- If the session is valid, set end_time to the later of its stored value and authentication time plus one hour. Use GREATEST(end_time, requested_end_time) so a refresh never moves expiration backward. Keep start_time and the ticket unchanged.
- Commit the refresh before endpoint-specific processing. A later argument, permission, conflict, or action error does not undo the refresh.
- If the matching session is expired, delete its row and commit that deletion before returning an authentication error.
- Missing, incorrect, replaced, or expired tickets return HTTP 401. They do not allow the requested action to begin.
- A request carrying an old or incorrect ticket must never refresh or delete a replacement session belonging to that user.
- Authentication does not replace the existing checks of current organization membership, role, or visibility.

## Logout

- Use POST /users/logout.
- Logout requires the user's bearer ticket and the existing request body with user_id and an empty args object.
- Reject nonempty args with HTTP 422 before reading or deleting a session. This is the explicit exception to performing endpoint-specific validation after authentication changes.
- Check the ticket before logging the user out.
- A valid logout deletes the matching session row and returns an empty HTTP 204 response after the deletion commits.
- An expired matching session is deleted, and logout returns HTTP 401 saying the user is already logged out.
- A missing session also returns HTTP 401 saying the user is already logged out.
- An incorrect or replaced ticket returns HTTP 401 with a different explanation. It must not say already logged out when another current session exists.
- An incorrect or replaced ticket must leave the current session unchanged.

- Missing or malformed Bearer headers also return HTTP 401 saying the user is already logged out.
- Creation and login call parse_account_args; logout calls parse_request_envelope. These helpers live in utils/common/verify.py and do not authenticate or modify sessions. The common parser takes only Request and validates/refreshes sessions for all other protected frontend APIs.
- Session lookup locks by user_id and returns the stored ticket hash and expiration. Compare the hash before refreshing or deleting by user_id in the same transaction.

## Requests already in progress

- Check authentication once when admitting a request.
- A protected request is admitted only after its ticket check succeeds and its required session change commits. Parser entry alone does not admit it.
- A request already admitted may finish after logout or a replacement login invalidates its ticket.
- This includes an active chat stream and meeting summary generation.
- Later requests using the invalidated ticket fail authentication.

## Zoom browser callback

- GET /oauth/zoom/callback remains separate from the frontend API request format and does not require an application session ticket.
- Keep its normal browser-to-app forwarding behavior.
- Require state with either a successful code or access_denied. The code-only testing branch and ZOOM_TEST_USER_ID setting have been removed.
- POST /zoom/connect and the other Zoom APIs called by the frontend require the application session ticket.
- Application session tickets and stored Zoom access/refresh tokens remain separate credentials with separate purposes.

## Database setup and delivery

- core/db/create.sql creates the complete schema, including password_hash and sessions. Deploying the runtime alone does not update an existing database; the approved setup requires an explicit stop/delete/create/start when rebuilding is authorized.
- Preserve the seeded admin account and use a salted hash of its approved password.
- The admin hash was generated once with the same scrypt settings as hash_password and is stored in encoded form in create.sql. Rebuilds reuse that stored hash. No separate provisioning script, environment setting, or recurring hash-generation step is needed.
- Existing databases are not changed automatically by editing create.sql.
- Database reconstruction remains a separate, explicit maintenance action.
- The agreed work concerns the backend and its API contract. Frontend implementation is separate.
- Passwords and plaintext tickets must not appear in logs, fixtures, comments, or committed documentation. Database setup contains only the approved admin password's salted hash.

## Excluded choices

- DO NOT expand the implemented account/session behavior without an explicit user request.
- DO NOT automatically log in a newly created account.
- DO NOT create a second account for an existing normalized username or overwrite its password, names, or session during signup.
- DO NOT accept only a user ID as authentication for a protected frontend API.
- DO NOT put session tickets in the JSON request body or URL. Use the Authorization header.
- DO NOT store plaintext passwords or plaintext session tickets in the database.
- DO NOT use a plain SHA-256 password hash. Passwords use salted scrypt; random session tickets use SHA-256.
- DO NOT add Argon2id or another password-hashing dependency for this design.
- DO NOT allow whitespace in passwords or accept passwords outside the agreed 8–20 character range.
- DO NOT trim, lowercase, or otherwise silently change a password.
- DO NOT keep multiple current session rows for one user.
- DO NOT track device identity to decide which session row to replace. Replacement is based on user_id.
- DO NOT invalidate another user's session merely because both accounts were used on the same device.
- DO NOT delete and recreate the session row during login. Insert or update on conflict, preserving session_id.
- DO NOT rotate the ticket or reset start_time during an ordinary refresh.
- DO NOT shorten end_time during a refresh or use parser-entry time to decide whether a session has expired.
- DO NOT delete a session for logout before confirming that args is empty.
- DO NOT add a separate refresh API; protected frontend calls refresh the session through input parsing.
- DO NOT roll back a committed refresh because the later endpoint operation fails.
- DO NOT return an expired-session error before its row deletion has committed.
- DO NOT let a stale ticket modify or delete a newer session.
- DO NOT use the already logged out explanation for an incorrect or replaced ticket when a current session exists.
- DO NOT cancel already-admitted requests solely because logout or another login invalidates their ticket.
- DO NOT require an application bearer ticket on the Zoom browser callback or restore a code-only test-user branch.
- DO NOT confuse application sessions with Zoom token refresh or change Zoom credential ownership through this feature.
- DO NOT replace organization permission checks with session authentication.
- DO NOT add migrations, automatic schema changes, or an automatic database reset for this work.
- DO NOT add special malformed-stored-hash handling or a separate admin-password provisioning system.
- DO NOT add frontend implementation as part of this backend design.
