"""Expose organization discovery, registration, roster reads, and deletion."""

from datetime import UTC, datetime
from fastapi import HTTPException, Request
from starlette.responses import JSONResponse, Response
from psycopg import OperationalError
from psycopg.errors import UniqueViolation
from psycopg_pool import PoolTimeout
from utils.verify.verify import parse_api_request
from utils.db.organizations import (get_organization, lock_organization, list_user_organizations,
                                    find_organization, list_all_organizations, insert_organization,
                                    delete_organization)
from utils.db.members import list_member_positions, list_organization_members, insert_membership


async def handle_read_organization(request: Request):
    """Return the caller's organization roster with derived leadership and display ordering."""
    try:
        parsed = await parse_api_request(request, 'organizations/read')
        user_id, args = parsed['user_id'], parsed['args']
        org_id = args.get('org_id')
        if type(org_id) is not int or not -(2 ** 31) <= org_id < 2 ** 31:
            raise HTTPException(422, detail='org_id must be a supported integer.')
        async with request.app.state.pool.connection() as connection:
            positions_by_user_id = {row['user_id']: row['position'] for row in
                                    await list_member_positions(connection, org_id, [user_id])}
            actor_position = positions_by_user_id.get(user_id)
            if actor_position is None:
                raise HTTPException(422, detail='Organization membership is required.')
            organization = await get_organization(connection, org_id)
            roster = await list_organization_members(connection, org_id)
            people = [person | {'position': 'Leader' if person['user_id'] == organization['leader_id']
                                else person['position']} for person in roster]
            people.sort(key=lambda person: (('Leader', 'Executive', 'Member').index(person['position']),
                                            person['first_name'], person['last_name'], person['user_name']))
        return dict(org_name=organization['org_name'], people_count=len(people), people=people)
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None


async def handle_list_organizations(request: Request):
    """Return current memberships ordered by the caller's display role and organization name."""
    try:
        parsed = await parse_api_request(request, 'organizations/list')
        user_id = parsed['user_id']
        async with request.app.state.pool.connection() as connection:
            memberships = await list_user_organizations(connection, user_id)
            organizations = [dict(org_id=row['org_id'], org_name=row['org_name'],
                                  position='Leader' if row['leader_id'] == user_id else row['position'])
                             for row in memberships]
            organizations.sort(key=lambda row: (('Leader', 'Executive', 'Member').index(row['position']), row['org_name']))
        return dict(organizations=organizations)
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None


async def handle_search_organizations(request: Request):
    """Find an exact normalized name or return all organizations as the search fallback."""
    try:
        parsed = await parse_api_request(request, 'organizations/search')
        query = parsed['args'].get('query')
        if not isinstance(query, str):
            raise HTTPException(422, detail='query must be a string.')
        query = query.strip().lower()
        async with request.app.state.pool.connection() as connection:
            organization = await find_organization(connection, query)
            organizations = [organization] if organization is not None else await list_all_organizations(connection)
        return dict(found=organization is not None, organizations=organizations)
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None


async def handle_register_organization(request: Request):
    """Create an organization and the caller's Executive leader membership atomically."""
    try:
        parsed = await parse_api_request(request, 'organizations/register')
        user_id, args = parsed['user_id'], parsed['args']
        org_name = args.get('org_name')
        if not isinstance(org_name, str) or not org_name.strip():
            raise HTTPException(422, detail='org_name must be a nonblank string.')
        org_name = org_name.strip().lower()
        async with request.app.state.pool.connection() as connection:
            try:
                org_id = await insert_organization(connection, org_name, user_id, datetime.now(UTC))
            except UniqueViolation:
                raise HTTPException(409, detail='Organization name already exists.') from None
            await insert_membership(connection, org_id, user_id, 'Executive')
        return JSONResponse(dict(org_id=org_id, org_name=org_name), status_code=201)
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None


async def handle_delete_organization(request: Request):
    """Delete a Leader-owned organization and its dependent records while preserving users."""
    try:
        parsed = await parse_api_request(request, 'organizations/delete')
        user_id, args = parsed['user_id'], parsed['args']
        org_id = args.get('org_id')
        if type(org_id) is not int or not -(2 ** 31) <= org_id < 2 ** 31:
            raise HTTPException(422, detail='org_id must be a supported integer.')
        async with request.app.state.pool.connection() as connection:
            await lock_organization(connection, org_id)
            positions_by_user_id = {row['user_id']: row['position'] for row in
                                    await list_member_positions(connection, org_id, [user_id])}
            actor_position = positions_by_user_id.get(user_id)
            if actor_position != 'Leader':
                raise HTTPException(422, detail='Leader authority is required.')
            await delete_organization(connection, org_id)
        return Response(status_code=204)
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None
