"""Expose organization discovery, registration, roster reads, and deletion."""

from contextlib import ExitStack
from datetime import UTC, datetime
from fastapi import HTTPException, Request
from starlette.responses import JSONResponse, Response
from psycopg.errors import UniqueViolation
from utils.common.credential import validate_api_request
from utils.common.guards import claim_meeting_guard
from utils.common.verify import validate_id
from utils.information.members import validate_member, validate_president
from utils.db.organizations import (get_organization, lock_organization, list_user_organizations,
                                    find_organization, list_all_organizations, insert_organization,
                                    delete_organization)
from utils.db.members import list_organization_members
from utils.db.users import lock_user_account
from utils.db.meetings import load_organization_meetings
from utils.db.tasks import load_one_task_full_history, load_organization_tasks
from utils.search.indexing import publish_keyword_changes


async def handle_read_organization(request: Request):
    """Return the caller's organization roster."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    org_id = validate_id(args.get('org_id'), 'org_id')
    async with request.app.state.pool.connection() as connection:
        # Load user's position to check if the user belongs to the request org.
        await validate_member(connection, org_id, user_id, detail='Organization membership is required.')
        # Get the name of the org.
        organization = await get_organization(connection, org_id)
        # Get the memebers.
        people = await list_organization_members(connection, org_id)
    return dict(org_name=organization['org_name'], people_count=len(people), people=people)


async def handle_list_organizations(request: Request):
    """Return current memberships of the caller."""
    parsed = await validate_api_request(request)
    user_id = parsed['user_id']

    async with request.app.state.pool.connection() as connection:
        organizations = await list_user_organizations(connection, user_id)
    return dict(organizations=organizations)


async def handle_search_organizations(request: Request):
    """Find an exact normalized name or return all organizations as the search fallback."""
    parsed = await validate_api_request(request)
    query = parsed['args'].get('query')
    if not isinstance(query, str):
        raise HTTPException(422, detail='query must be a string.')
    query = query.strip().lower()
    async with request.app.state.pool.connection() as connection:
        organization = await find_organization(connection, query)
        # If exact match is not found, return all orgs.
        organizations = [organization] if organization is not None else await list_all_organizations(connection)
    return dict(found=organization is not None, organizations=organizations)


async def handle_register_organization(request: Request):
    """Create an organization and the caller's Executive leader membership atomically."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_name = args.get('org_name')
    if not isinstance(org_name, str) or not org_name.strip():
        raise HTTPException(422, detail='org_name must be a nonblank string.')
    org_name = org_name.strip().lower()
    async with request.app.state.pool.connection() as connection:
        if not await lock_user_account(connection, user_id):
            raise HTTPException(422, detail='Requested item is unavailable.')
        # The organization, built-in roles, and first President share this transaction.
        try:
            org_id = await insert_organization(connection, org_name, user_id, datetime.now(UTC))
        except UniqueViolation:
            raise HTTPException(409, detail='Organization name already exists.') from None
    return JSONResponse(dict(org_id=org_id, org_name=org_name), status_code=201)


async def handle_delete_organization(request: Request):
    """Delete an organization and remove its meeting and history entries from Tantivy."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    org_id = validate_id(args.get('org_id'), 'org_id')

    with ExitStack() as claims:
        async with request.app.state.pool.connection() as connection:
            # One change related to an org at a time.
            await lock_organization(connection, org_id)
            await validate_president(connection, org_id, user_id)
            meetings = await load_organization_meetings(connection, org_id)
            meeting_ids = [meeting['meeting_id'] for meeting in meetings]
            for meeting_id in meeting_ids:
                claims.enter_context(claim_meeting_guard(request, meeting_id))
            tasks = await load_organization_tasks(connection, org_id)
            history_ids = []
            for task in tasks:
                histories = await load_one_task_full_history(connection, task['task_id'])
                history_ids.extend(history['task_history_id'] for history in histories)
            await delete_organization(connection, org_id)
    await publish_keyword_changes(request.app.state.search, meeting_ids, history_ids, [])
    return Response(status_code=204)
