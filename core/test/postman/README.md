# Simple session API checks in Postman

1. Import sessions.postman_collection.json into Postman.
2. Open the collection's Variables tab and set base_url to your backend address. The default is the repository's local development address, http://127.0.0.1:8000. Do not include a trailing slash.
3. Run requests 01–12 in order with the Collection Runner, using one iteration. You can also send them individually in that order.
4. Read each request's Test Results. Account creation generates a username and password; login captures the ticket automatically. No admin credentials or separate environment import are needed.

The session APIs are not implemented yet. Their requests will fail until implementation; this collection does not start the server or change its code/schema. Each run creates one account in the selected database and leaves that account in place after logout.

| Requests | Expected behavior |
| --- | --- |
| 01 | Account creation returns 201 and an integer user_id. |
| 02 | Login returns 200, a ticket, and an expiration approximately one hour away. |
| 03 | The ticket permits an organization-list request and triggers session refresh. |
| 04 | Omitting the ticket returns 401. |
| 05–07 | Wrong-password login returns 401; nonempty logout args return 422; the original session remains usable. |
| 08–10 | Another login replaces the ticket; the old ticket returns 401 while the new ticket still works. |
| 11–12 | Logout returns empty 204; repeating it returns 401 saying already logged out. |

## Optional expiration check

- After request 02 or 08, make no further authenticated requests for slightly more than one hour.
- Send request 03. It should return 401 because the session expired; its ordinary 200 assertion will intentionally fail in this manual scenario.
- Send request 12. It should return 401 saying already logged out.
- Send request 02 to log in again.

Postman checks API responses. It cannot directly prove password/ticket hash storage, the updated expiration after a refresh, or database locking because those values are not exposed by the agreed APIs. Use the Python/native database suite for those checks. Do not add a diagnostic endpoint just for these tests.

Scripts use Postman's [post-response tests](https://learning.postman.com/docs/tests-and-scripts/write-scripts/test-scripts/) and [generated variables](https://learning.postman.com/docs/tests-and-scripts/write-scripts/variables-list/). They do not print credentials to the console.
