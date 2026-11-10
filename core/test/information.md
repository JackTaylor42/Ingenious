# Information test map

This stage implements the 28 APIs in [information_description.md](../implementation/information_description.md), following the exact function order in [information.md](../implementation/information.md). The preceding stage is **Server and Chat**, mapped in [plan.md](plan.md). The shared input verifier, error formatter, middleware, and lifespan keep their Server and Chat tests; Information adds composition and regression coverage.

The 12 existing Information implementation steps are complete. The approved manual extraction/read changes are planned: revised reader tests require --zoom-step 17 in addition to their Information step. The old diagnostic filter is retired; new POST /meetings/summary is mapped with the five-function extension in [summary.md](summary.md). Selecting a milestone imports its real modules and fails on missing implementation. Collection itself does not prove correctness. The completed native database run and branch-coverage review are recorded in [validation.md](validation.md).

## Running in implementation order

Use the existing environment from the repository root. `--information-step N` includes all Information milestones through N, alongside Server and Chat. Omitted/zero selects Server and Chat only. Later milestones are reported as deselected, not passed or skipped. Add `-m information` to select only Information. Database cases require `--database` and a user-supplied dedicated `TEST_DATABASE_DSN`. Use [the test database workflow](README.md#test-database-workflow) to load the environment, prepare the current schema, and clean it up; pass `--information-step N` through that wrapper when the selected implementation exists. The direct commands below require an already-initialized test schema. Fixtures do not read credential files, apply setup SQL, create databases, or replace schemas; the external wrapper owns its temporary schema.

- `core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test -q`
- `core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test --information-step 1 -q`
- `core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test --information-step 6 -m "information and not integration" -q`
- `core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test --information-step 12 -m "information and integration" --database -q`
- `core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test --information-step 12 --database --cov=core --cov-config=core/test/pyproject.toml --cov-branch --cov-report=term-missing`

A selected step expects every earlier dependency to exist. Helpers and handlers import lazily, so later files never prevent an earlier step from collecting. SQL boundary tests are isolated units; their native PostgreSQL counterparts verify SQL meaning. Handler units mount one real handler and replace its named dependencies; the ASGI adapter only supplies HTTP requests/responses. Integration tests compose real functions and replace only SQL/external boundaries, or use the native database.

| Step | Implement first | Unit tests | Integration checkpoint |
| --- | --- | --- | --- |
| 1 | save_request; users SQL; verifier import relocation | test_information_sql.py (common/users); existing test_chat.py and test_database.py | Verifier import relocation; native user/audit round trip and cascades |
| 2 | Organization SQL, then membership SQL | test_information_sql.py (organizations/members) | Native deferred creation, derived positions, transfer and membership operations |
| 3 | Task SQL, then meeting SQL | test_information_sql.py (tasks/meetings) | Native snapshots/filters/outcomes; meeting metadata and deletion/cascades |
| 4 | require_task, require_meeting | test_information_helpers.py | Native wrong-organization/missing/snapshot-less records |
| 5 | Four task reasoning helpers | test_information_helpers.py | Real change_task_field + require_task |
| 6 | remove_membership | test_information_helpers.py | Real membership removal + assignment cleanup |
| 7 | Summary reader; revised contracts additionally require Zoom step 17 | test_information_helpers.py | Four-field artifact with stored people/visibility-skipped tasks; old diagnostic filter retired |
| 8 | Five organization handlers | test_information_handlers.py; test_information_organizations.py | Native creation/read/search, original audit and failed action |
| 9 | Six member handlers; user deletion | test_information_handlers.py; test_information_members.py; test_information_users.py | Native demotion/transfer/account deletion, multi-org rollback, pending-chat admission recheck |
| 10 | Eleven task handlers | test_information_handlers.py; test_information_tasks.py | Native creation/edit/history/list/visibility/assignment/deletion lifecycle and failed-first-snapshot rollback |
| 11 | Five existing meeting handlers; revised read cases also require Zoom step 17 | test_information_handlers.py; test_information_meetings.py | Current linked tasks, stored visibility skips, visibility/source deletion and rollback |
| 12 | Explicit main route registration | test_information_integration.py | Real application middleware and registered APIs using native pool |

## Shared branch matrices

`test_information_sql.py` applies `test_sql_result_and_caller_ownership` and `test_sql_execute_errors_propagate_without_http_translation` to **every** SQL function, including cancellation. Read/ID-producing functions also use `test_sql_fetch_failure_is_not_swallowed`; applicable queries/writes use `test_sql_missing_record_result`. Native tests are in `test_information_postgres.py`.

`test_information_handlers.py` applies `test_each_handler_success_shape_and_connection_boundary`, `test_shared_verifier_error_stops_each_handler`, `test_action_exception_rolls_back_and_propagates`, `test_database_unavailability_is_controlled_503`, `test_non_connection_database_error_propagates`, and `test_cancellation_inside_action_is_not_http_error` to **all 28 handlers**. Required arguments get missing/type/range cases. All applicable actors get None/Member/Executive/Leader permission cases. Error responses contain only string detail, updates have no body, read/preview operations do not lock, and mutations lock before final permission/current-state reads.

Unavailability cases inject native PoolTimeout and SQLSTATE ConnectionFailure at verification, pool acquisition, query, and commit. Both are database-connection availability failures; generic RuntimeError must propagate to the existing 500 formatter. These tests do not classify every psycopg error as 503. Unexpected errors, cancellation, and known business conflicts remain distinct.

## SQL functions

| Function | File | Information step | Unit branches | Native integration test |
| --- | --- | --- | --- | --- |
| check_user | utils/db/users.py | 1 | Shared SQL matrices. Existing/missing Boolean, read-only, parameterized lookup; no HTTP translation. | test_native_user_helpers_and_audit |
| load_people | utils/db/users.py | 1 | Shared SQL matrices. Empty, duplicate and absent IDs; native name ordering including username ties; deleted-user null names and trailing ID order. | test_native_user_helpers_and_audit |
| delete_user | utils/db/users.py | 1 | Shared SQL matrices. Affected count/zero; native request/message/membership cascades and preserved historical identity. | test_native_user_helpers_and_audit |
| get_organization | utils/db/organizations.py | 2 | Shared SQL matrices. Present/absent row; explicit metadata; no row lock. | test_native_organization_and_membership_catalog |
| lock_organization | utils/db/organizations.py | 2 | Shared SQL matrices. Present/absent None; FOR NO KEY UPDATE; caller retains transaction ownership. | test_native_organization_and_membership_catalog |
| list_user_organizations | utils/db/organizations.py | 2 | Shared SQL matrices. Stored Member/Executive roles and leadership ID, absent user empty; handler derives display role. | test_native_organization_and_membership_catalog |
| find_organization | utils/db/organizations.py | 2 | Shared SQL matrices. Exact normalized match or None; SQL does not normalize. | test_native_organization_and_membership_catalog |
| list_all_organizations | utils/db/organizations.py | 2 | Shared SQL matrices. All names/IDs in ascending name order; empty boundary result. | test_native_organization_and_membership_catalog |
| list_user_led_organizations | utils/db/organizations.py | 2 | Shared SQL matrices. Only leader-owned IDs, sorted; empty result. | test_native_organization_and_membership_catalog |
| insert_organization | utils/db/organizations.py | 2 | Shared SQL matrices. Generated ID, actual leader, defer only named membership constraint; membership inserted in same transaction. | test_native_organization_and_membership_catalog |
| update_organization_leader | utils/db/organizations.py | 2 | Shared SQL matrices. Affected count/zero, change leader only; no implicit promotion. | test_native_organization_and_membership_catalog |
| delete_organization | utils/db/organizations.py | 2 | Shared SQL matrices. Affected count/zero; native owned-data cascade, preserve users/audit/chat. | test_native_organization_and_membership_catalog |
| list_organization_members | utils/db/members.py | 2 | Shared SQL matrices. Current names and stored roles only; missing org empty; handler owns display ordering. | test_native_organization_and_membership_catalog |
| insert_membership | utils/db/members.py | 2 | Shared SQL matrices. New row one; duplicate zero without overwriting stored role. | test_native_organization_and_membership_catalog |
| update_member_role | utils/db/members.py | 2 | Shared SQL matrices. Affected count/zero, stored role only; actor permission outside SQL. | test_native_organization_and_membership_catalog |
| delete_membership | utils/db/members.py | 2 | Shared SQL matrices. Affected count/zero, delete belongs only. | test_native_organization_and_membership_catalog |
| load_organization_tasks | utils/db/tasks.py | 3 | Shared SQL matrices. Highest ID despite reversed timestamps; latest-before-visibility/assignment filters; null/empty/subset IDs; combined filters; any historical meeting link; cross-org/no-snapshot exclusion. | test_native_latest_task_filters_history_and_outcomes |
| load_task | utils/db/tasks.py | 3 | Full latest snapshot by org/task; missing, foreign org, and no history yield None; seven mutable fields preserved. | test_native_latest_task_filters_history_and_outcomes |
| load_task_history | utils/db/tasks.py | 3 | Shared SQL matrices. Descending ID despite timestamps; explicit snapshot fields and nullable left-joined source metadata; empty result. | test_native_latest_task_filters_history_and_outcomes |
| count_task_history | utils/db/tasks.py | 3 | Shared SQL matrices. Multiple and zero versions. | test_native_latest_task_filters_history_and_outcomes |
| load_meeting_related_tasks | utils/db/tasks.py | 3 | Shared SQL matrices. Latest meeting-related task summary, Boolean creation classification, historical links, current/deleted assignee names, empty result. | test_native_latest_task_filters_history_and_outcomes |
| insert_task | utils/db/tasks.py | 3 | Shared SQL matrices. Generated ownership ID; caller inserts first snapshot atomically. | test_native_latest_task_filters_history_and_outcomes |
| insert_manual_snapshot | utils/db/tasks.py | 3 | Shared SQL matrices. Seven explicit changing fields, supplied editor, null meeting; generated ID/current clock timestamp; no copied history/source/timestamp. | test_native_latest_task_filters_history_and_outcomes |
| delete_task | utils/db/tasks.py | 3 | Shared SQL matrices. Affected count/zero; history cascade, source meeting retained. | test_native_latest_task_filters_history_and_outcomes |
| load_meeting | utils/db/meetings.py | 3 | Single organization-owned row or None; effective time, registrant identity; no redundant raw time/UUID fields. | test_native_meeting_metadata_order_preserved_sources_and_org_cascades |
| load_organization_meetings | utils/db/meetings.py | 3 | Shared SQL matrices. Organization list/missing; actual-or-scheduled time and actual-exists flag; descending time/ID ties; separate statuses; 64-bit Zoom number; nested/deleted registrant. | test_native_meeting_metadata_order_preserved_sources_and_org_cascades |
| set_meeting_visibility | utils/db/meetings.py | 3 | Shared SQL matrices. Affected count/zero; change meeting only, no tasks/status modifications. | test_native_meeting_metadata_order_preserved_sources_and_org_cascades |
| delete_meeting | utils/db/meetings.py | 3 | Shared SQL matrices. Affected count/zero; tasks/history/source IDs/files retained. | test_native_meeting_metadata_order_preserved_sources_and_org_cascades |

## Reusable helpers

Unit tests below are in `test_information_helpers.py`. Composition tests are in `test_information_integration.py`; native database tests are in `test_information_postgres.py`.

| Function | File | Information step | Unit tests | Integration | Branches |
| --- | --- | --- | --- | --- | --- |
| require_task | utils/information/tasks.py | 4 | test_require_element; test_require_query_failure | test_change_field_composes_real_require_task | Present/restricted data returned without actor checks; missing data is generic 422; SQL filters receive selected organization/ID; failure and cancellation propagate. |
| require_meeting | utils/information/meetings.py | 4 | test_require_element; test_require_query_failure | test_native_require_helpers_reject_wrong_org_and_snapshotless_task | Present data, absent/wrong-organization 422, restricted visibility left to handler, failure/cancellation. |
| validate_assignees | utils/information/tasks.py | 5 | test_validate_assignees; test_task_helper_failure_stops_composition | test_native_task_lifecycle_history_visibility_and_failed_actions | Empty, order-preserving deduplication, all three roles, restricted eligibility, absent membership, first failure, one batched lookup; no person/existence lookup. |
| visibility_effects | utils/information/tasks.py | 5 | test_visibility_effects; test_task_helper_failure_stops_composition | test_native_meeting_linked_visibility_skips_and_source_deletion | Both unchanged transitions, both changed transitions, no restoration, Member removal, missing-membership cleanup invariant, Executive/Leader retention, sorting/deduplication, empty input, no query for reopening/unchanged. |
| change_task_field | utils/information/tasks.py | 5 | test_change_task_field; test_task_helper_failure_stops_composition | test_change_field_composes_real_require_task | All four fields, null/empty clearing, ordered to-dos, both statuses, completed edits, unchanged 409, unavailable 422, full fetched-row mutation, unchanged metadata retained in memory, explicit-field persistence, no database write here. |
| remove_user_assignments | utils/information/tasks.py | 5 | test_remove_user_assignments; test_task_helper_failure_stops_composition | test_membership_removal_composes_real_assignment_cleanup | Both visibility modes (all means both groups), empty and multiple tasks, completed tasks, preserve other fields, failure/cancellation. |
| remove_membership | utils/information/members.py | 6 | test_remove_membership_composition | test_membership_removal_composes_real_assignment_cleanup | Prepare both visibility groups before deleting membership; return changes without inserting snapshots; preparation/deletion failures stop later work. |
| check_summary_people_format | utils/information/meetings.py | 7 | Exact person keys, integer IDs excluding Boolean, nullable/string names, empty arrays and malformed people; exercised through the summary reader. | test_summary_discards_error_reason_and_preserves_stored_names |
| load_meeting_summary | utils/information/meetings.py | 7 | test_summary_valid_fields_and_missing_fields; test_summary_invalid_field_keeps_valid_siblings; test_summary_unavailable_is_all_null; test_summary_relative_path_uses_core_root_not_working_directory; test_summary_cancellation_propagates | test_summary_reader_returns_stored_people_and_visibility_skips | Planned step 17: four fields, stored Person objects and skipped entries with only task_name, due_date, and assignees, no error_reason/old diagnostic conversion, malformed fields, empty lists, missing files/config, valid siblings, core-relative paths and cancellation. |

## API handlers

Every row also receives the shared handler matrices above. The named module-specific unit file covers its response fields, ordering, empty results, and action-specific conflicts. Each file contains separate parameterized cases, not a test that stops checking later APIs after the first failure.

| Function | File | Information step | Route | Specific unit file | Native integration checkpoint |
| --- | --- | --- | --- | --- | --- |
| handle_read_organization | handlers/organizations.py | 8 | /organizations/read | test_information_organizations.py | test_native_organization_handlers_audit_and_registration_rollback |
| handle_list_organizations | handlers/organizations.py | 8 | /organizations/list | test_information_organizations.py | test_native_organization_handlers_audit_and_registration_rollback |
| handle_search_organizations | handlers/organizations.py | 8 | /organizations/search | test_information_organizations.py | test_native_organization_handlers_audit_and_registration_rollback |
| handle_register_organization | handlers/organizations.py | 8 | /organizations/register | test_information_organizations.py | test_native_organization_handlers_audit_and_registration_rollback |
| handle_delete_organization | handlers/organizations.py | 8 | /organizations/delete | test_information_organizations.py | test_native_organization_handlers_audit_and_registration_rollback |
| handle_add_member | handlers/members.py | 9 | /organizations/add-member | test_information_members.py | test_native_demotion_transfer_departure_and_account_cascades |
| handle_preview_member_role | handlers/members.py | 9 | /organizations/member-role-preview | test_information_members.py | test_native_demotion_transfer_departure_and_account_cascades |
| handle_change_member_role | handlers/members.py | 9 | /organizations/member-role | test_information_members.py | test_native_demotion_transfer_departure_and_account_cascades |
| handle_transfer_leadership | handlers/members.py | 9 | /organizations/transfer-leadership | test_information_members.py | test_native_demotion_transfer_departure_and_account_cascades |
| handle_remove_member | handlers/members.py | 9 | /organizations/remove-member | test_information_members.py | test_native_remove_and_leave_cleanup_both_visibility_groups |
| handle_leave_organization | handlers/members.py | 9 | /organizations/leave | test_information_members.py | test_native_remove_and_leave_cleanup_both_visibility_groups |
| handle_delete_user | handlers/users.py | 9 | /users/delete | test_information_users.py | test_native_demotion_transfer_departure_and_account_cascades |
| handle_list_tasks | handlers/tasks.py | 10 | /tasks/list | test_information_tasks.py | test_native_task_lifecycle_history_visibility_and_failed_actions |
| handle_create_task | handlers/tasks.py | 10 | /tasks/create | test_information_tasks.py | test_native_task_lifecycle_history_visibility_and_failed_actions |
| handle_read_task | handlers/tasks.py | 10 | /tasks/read | test_information_tasks.py | test_native_task_lifecycle_history_visibility_and_failed_actions |
| handle_read_task_history | handlers/tasks.py | 10 | /tasks/history | test_information_tasks.py | test_native_task_lifecycle_history_visibility_and_failed_actions |
| handle_change_task_overview | handlers/tasks.py | 10 | /tasks/overview | test_information_tasks.py | test_native_task_lifecycle_history_visibility_and_failed_actions |
| handle_change_task_to_dos | handlers/tasks.py | 10 | /tasks/to-dos | test_information_tasks.py | test_native_task_lifecycle_history_visibility_and_failed_actions |
| handle_change_task_due_date | handlers/tasks.py | 10 | /tasks/due-date | test_information_tasks.py | test_native_task_lifecycle_history_visibility_and_failed_actions |
| handle_change_task_status | handlers/tasks.py | 10 | /tasks/status | test_information_tasks.py | test_native_task_lifecycle_history_visibility_and_failed_actions |
| handle_change_task_visibility | handlers/tasks.py | 10 | /tasks/visibility | test_information_tasks.py | test_native_task_lifecycle_history_visibility_and_failed_actions |
| handle_change_task_assignees | handlers/tasks.py | 10 | /tasks/assignees | test_information_tasks.py | test_native_task_lifecycle_history_visibility_and_failed_actions |
| handle_delete_task | handlers/tasks.py | 10 | /tasks/delete | test_information_tasks.py | test_native_task_lifecycle_history_visibility_and_failed_actions |
| handle_list_meetings | handlers/meetings.py | 11 | /meetings/list | test_information_meetings.py | test_native_meeting_linked_visibility_skips_and_source_deletion |
| handle_read_meeting | handlers/meetings.py | 11 | /meetings/read | test_information_meetings.py | test_native_meeting_linked_visibility_skips_and_source_deletion |
| handle_generate_meeting_summary | handlers/meetings.py | Zoom 16 | /meetings/summary | test_summary_handlers.py | test_summary_integration.py |
| handle_preview_meeting_visibility | handlers/meetings.py | 11 | /meetings/visibility-preview | test_information_meetings.py | test_native_meeting_linked_visibility_skips_and_source_deletion |
| handle_change_meeting_visibility | handlers/meetings.py | 11 | /meetings/visibility | test_information_meetings.py | test_native_meeting_linked_visibility_skips_and_source_deletion |
| handle_delete_meeting | handlers/meetings.py | 11 | /meetings/delete | test_information_meetings.py | test_native_meeting_linked_visibility_skips_and_source_deletion |

## Deliberately excluded

No tests require Repeatable Read, preview reservations, retries, distributed guards, crash recovery, assignment indicators across devices, meeting creation, source/transcript retrieval, processing workers, or a summary writer. Summary/transcript artifacts are not added to ignore rules. Read consistency and account coordination are limited to the decisions in the documents.

The current plan fixes names, keyword filters, plain dictionary fields, and positional input order; bindings follow those contracts. SQL aliases for scalar counts are not specified, so the count boundary double provides common count aliases. Adjust a binding for an equivalent implementation without weakening response, transaction, access, or ordering assertions. Native tests are the final check on SQL semantics.

Run both stages after each milestone. When all functions exist, run the full database suite with branch coverage and inspect every uncovered source branch. Add a case for a required branch or document an unreachable/excluded branch before claiming full coverage. The completed run covers all 1,456 runtime statements and 500 branches; this measures Python control flow, while native PostgreSQL tests verify SQL behavior.

## Collected inventory

The current inventory contains 1,256 Information cases: 1,237 unit/architecture cases and 19 integration cases, including 16 native PostgreSQL cases. Two additional catalog/documentation checks run by default. The per-step counts below include cases introduced at that step; --information-step selects the cumulative total.

| Information step | New cases |
| --- | --- |
| 1 | 20 |
| 2 | 69 |
| 3 | 48 |
| 4 | 9 |
| 5 | 44 |
| 6 | 4 |
| 7 | 31 |
| 8 | 122 |
| 9 | 257 |
| 10 | 454 |
| 11 | 195 |
| 12 | 3 |

## API-specific test names

These supplement the shared matrices and identify the exact unit cases for each handler in the API table. A parameterized test appears under each route it exercises.

| Route | Test file | Specific cases |
| --- | --- | --- |
| /organizations/read | test_information_organizations.py | test_read_organization_role_name_and_username_tie_order |
| /organizations/list | test_information_organizations.py | test_list_organizations_role_then_name |
| /organizations/search | test_information_organizations.py | test_search_exact_or_complete_fallback |
| /organizations/register | test_information_organizations.py | test_register_normalization_and_atomic_leader_membership; test_register_blank_name; test_register_duplicate_name_is_409; test_organization_action_failure_rolls_back |
| /organizations/delete | test_information_organizations.py | test_organization_action_failure_rolls_back |
| /organizations/add-member | test_information_members.py | test_join_is_self_only_member_and_never_overwrites |
| /organizations/member-role-preview | test_information_members.py | test_role_target_matrix; test_role_enum_and_self_target; test_demotion_preview_includes_completed_latest_tasks_and_status |
| /organizations/member-role | test_information_members.py | test_role_target_matrix; test_role_enum_and_self_target; test_demotion_prepares_restricted_changes_before_role_update; test_membership_action_failure_rolls_back |
| /organizations/transfer-leadership | test_information_members.py | test_transfer_promotes_only_member_before_changing_leader; test_self_transfer_is_conflict; test_membership_action_failure_rolls_back |
| /organizations/remove-member | test_information_members.py | test_remove_member_requires_demotion_first; test_departure_records_all_cleanup_with_actor_as_editor; test_membership_action_failure_rolls_back |
| /organizations/leave | test_information_members.py | test_departure_records_all_cleanup_with_actor_as_editor; test_membership_action_failure_rolls_back |
| /users/delete | test_information_users.py | test_account_leadership_rejection_changes_nothing; test_account_departures_lock_sorted_then_cleanup_and_delete_last; test_account_busy_guard_rejects_after_recording_without_releasing_other_owner; test_account_failure_releases_guard_and_rolls_back; test_account_cleanup_does_not_release_replaced_guard |
| /tasks/list | test_information_tasks.py | test_task_list_group_visibility_and_due_order; test_task_endpoint_value_validation |
| /tasks/create | test_information_tasks.py | test_create_task_initial_snapshot_and_response; test_task_endpoint_value_validation; test_task_action_failure_rolls_back |
| /tasks/read | test_information_tasks.py | test_task_read_and_history_latest_visibility; test_unavailable_task_propagates_without_writes; test_task_detail_preserves_database_person_order |
| /tasks/history | test_information_tasks.py | test_task_read_and_history_latest_visibility; test_history_full_snapshots_source_access_and_editor_fallback; test_unavailable_task_propagates_without_writes |
| /tasks/overview | test_information_tasks.py | test_four_field_handlers_delegate_and_insert_once; test_field_helper_conflict_has_only_message_and_no_current_task |
| /tasks/to-dos | test_information_tasks.py | test_four_field_handlers_delegate_and_insert_once; test_field_helper_conflict_has_only_message_and_no_current_task |
| /tasks/due-date | test_information_tasks.py | test_four_field_handlers_delegate_and_insert_once; test_field_helper_conflict_has_only_message_and_no_current_task |
| /tasks/status | test_information_tasks.py | test_four_field_handlers_delegate_and_insert_once; test_field_helper_conflict_has_only_message_and_no_current_task; test_task_endpoint_value_validation |
| /tasks/visibility | test_information_tasks.py | test_task_visibility_is_one_combined_snapshot; test_task_visibility_unchanged_does_not_insert; test_unavailable_task_propagates_without_writes; test_task_endpoint_value_validation |
| /tasks/assignees | test_information_tasks.py | test_assignee_conflicts_are_atomic; test_assignee_add_remove_dedup_and_complete_snapshot; test_assignee_single_direction_updates; test_invalid_assignee_addition_rejects_entire_edit; test_unavailable_task_propagates_without_writes |
| /tasks/delete | test_information_tasks.py | test_unavailable_task_propagates_without_writes; test_task_action_failure_rolls_back |
| /meetings/list | test_information_meetings.py | test_meeting_list_projection_visibility_statuses_and_registrant |
| /meetings/read | test_information_meetings.py | test_meeting_detail_access; test_meeting_detail_latest_tasks_counts_and_stored_visibility_skips; test_unavailable_meeting_has_same_422 |
| /meetings/visibility-preview | test_information_meetings.py | test_meeting_visibility_preview_skips_matching_and_includes_completed; test_meeting_preview_all_linked_tasks_already_match; test_unavailable_meeting_has_same_422; test_meeting_values_are_validated_before_action |
| /meetings/visibility | test_information_meetings.py | test_meeting_visibility_change_matrix; test_meeting_visibility_default_does_not_touch_tasks; test_meeting_values_are_validated_before_action; test_unavailable_meeting_has_same_422; test_meeting_write_failure_rolls_back |
| /meetings/delete | test_information_meetings.py | test_unavailable_meeting_has_same_422; test_meeting_write_failure_rolls_back |

Additional native rollback cases: test_native_task_creation_failure_leaves_no_ownership_row covers handle_create_task with real insert_task and an unsuccessful insert_manual_snapshot; test_native_linked_visibility_failure_rolls_back_prior_snapshots covers handle_change_meeting_visibility, insert_manual_snapshot, and set_meeting_visibility. test_native_account_failure_rolls_back_every_org_but_retains_audit covers handle_delete_user, remove_membership, assignment cleanup, and deletion rollback. test_native_pending_chat_rechecks_user_after_account_deleted covers the Information account endpoint together with Server and Chat admission.
