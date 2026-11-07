"""Exchange Zoom tokens and coordinate shared credential refresh transactions."""

import os
import logging
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit
import httpx
from fastapi import HTTPException
from psycopg.errors import ForeignKeyViolation
from utils.db.credentials import (load_credential, lock_issuer_credentials, upsert_credential,
                                  update_issuer_credentials, delete_issuer_credentials)


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


async def exchange_zoom_code(client, code):
    """Exchange a code for a complete token pair using the approved OAuth error mapping."""
    client_id = os.environ.get('ZOOM_CLIENT_ID', '')
    client_secret = os.environ.get('ZOOM_CLIENT_SECRET', '')
    redirect_url = os.environ.get('ZOOM_REDIRECT_URL', '')
    try:
        redirect = urlsplit(redirect_url)
        valid_redirect = (redirect.scheme == 'https' and redirect.hostname and
                          redirect.path == '/oauth/zoom/callback' and not redirect.query and
                          not redirect.fragment and redirect.username is None and redirect.password is None)
        redirect.port
    except ValueError:
        raise HTTPException(500, detail='Internal server error.') from None
    if not client_id.strip() or not client_secret.strip() or not valid_redirect:
        raise HTTPException(500, detail='Internal server error.')
    started_at = datetime.now(UTC)
    try:
        response = await client.post(
            'https://zoom.us/oauth/token', auth=httpx.BasicAuth(client_id, client_secret),
            data=dict(grant_type='authorization_code', code=code, redirect_uri=redirect_url),
        )
    except httpx.TimeoutException:
        raise HTTPException(504, detail='Zoom request timed out.') from None
    except (httpx.InvalidURL, httpx.UnsupportedProtocol, httpx.LocalProtocolError, ValueError):
        raise HTTPException(500, detail='Internal server error.') from None
    except httpx.RequestError as error:
        logger.warning('Zoom transport failed. operation=exchange_zoom_code error_type=%s',
                       type(error).__name__, extra=dict(operation='exchange_zoom_code', error_type=type(error).__name__))
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    logger.info('Zoom response received. operation=exchange_zoom_code status_code=%s',
                response.status_code, extra=dict(operation='exchange_zoom_code', status_code=response.status_code))
    try:
        payload = response.json()
    except ValueError:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    if not isinstance(payload, dict):
        raise HTTPException(502, detail='Unable to communicate with Zoom.')
    error = payload.get('error')
    if response.status_code == 400 and error == 'invalid_grant':
        raise HTTPException(422, detail='Zoom authorization code is invalid or expired.')
    if response.status_code == 401 and error == 'invalid_request' and payload.get('reason') == 'Invalid Token!':
        raise HTTPException(502, detail='Unable to communicate with Zoom.')
    if response.status_code in (400, 401) and error in (
            'invalid_client', 'unauthorized_client', 'unsupported_grant_type', 'invalid_scope', 'invalid_request'):
        raise HTTPException(500, detail='Internal server error.')
    access_token, refresh_token, expires_in = (payload.get(name) for name in ('access_token', 'refresh_token', 'expires_in'))
    if (response.status_code != 200 or 'error' in payload or not isinstance(access_token, str) or not access_token or
            not isinstance(refresh_token, str) or not refresh_token or type(expires_in) is not int or expires_in <= 0):
        raise HTTPException(502, detail='Unable to communicate with Zoom.')
    try:
        expires_at = started_at + timedelta(seconds=expires_in)
    except OverflowError:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    return dict(access_token=access_token, refresh_token=refresh_token, access_token_expires_at=expires_at)


async def _exchange_zoom_refresh_token(client, refresh_token):
    """Refresh a complete token pair, returning None only for definite refresh rejection."""
    client_id = os.environ.get('ZOOM_CLIENT_ID', '')
    client_secret = os.environ.get('ZOOM_CLIENT_SECRET', '')
    if not client_id.strip() or not client_secret.strip():
        raise HTTPException(500, detail='Internal server error.')
    started_at = datetime.now(UTC)
    try:
        response = await client.post(
            'https://zoom.us/oauth/token', auth=httpx.BasicAuth(client_id, client_secret),
            data=dict(grant_type='refresh_token', refresh_token=refresh_token),
        )
    except httpx.TimeoutException:
        raise HTTPException(504, detail='Zoom request timed out.') from None
    except (httpx.InvalidURL, httpx.UnsupportedProtocol, httpx.LocalProtocolError, ValueError):
        raise HTTPException(500, detail='Internal server error.') from None
    except httpx.RequestError:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    try:
        payload = response.json()
    except ValueError:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    if not isinstance(payload, dict):
        raise HTTPException(502, detail='Unable to communicate with Zoom.')
    error = payload.get('error')
    if response.status_code == 400 and error == 'invalid_grant':
        return None
    if response.status_code == 401 and error == 'invalid_request' and payload.get('reason') == 'Invalid Token!':
        return None
    if response.status_code in (400, 401) and error in (
            'invalid_client', 'unauthorized_client', 'unsupported_grant_type', 'invalid_scope', 'invalid_request'):
        raise HTTPException(500, detail='Internal server error.')
    access_token, refresh_token, expires_in = (payload.get(name) for name in ('access_token', 'refresh_token', 'expires_in'))
    if (response.status_code != 200 or 'error' in payload or not isinstance(access_token, str) or not access_token or
            not isinstance(refresh_token, str) or not refresh_token or type(expires_in) is not int or expires_in <= 0):
        raise HTTPException(502, detail='Unable to communicate with Zoom.')
    try:
        expires_at = started_at + timedelta(seconds=expires_in)
    except OverflowError:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    return dict(access_token=access_token, refresh_token=refresh_token, access_token_expires_at=expires_at)


async def load_zoom_user_id(client, access_token):
    """Return the provider-verified user ID from /users/me without retaining the profile."""
    try:
        response = await client.get('https://api.zoom.us/v2/users/me',
                                    headers={'Authorization': 'Bearer ' + access_token})
    except httpx.TimeoutException:
        raise HTTPException(504, detail='Zoom request timed out.') from None
    except (httpx.RequestError, httpx.InvalidURL, ValueError) as error:
        logger.warning('Zoom transport failed. operation=load_zoom_user_id error_type=%s',
                       type(error).__name__, extra=dict(operation='load_zoom_user_id', error_type=type(error).__name__))
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    logger.info('Zoom response received. operation=load_zoom_user_id status_code=%s',
                response.status_code, extra=dict(operation='load_zoom_user_id', status_code=response.status_code))
    try:
        payload = response.json()
    except ValueError:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    identity = payload.get('id') if isinstance(payload, dict) else None
    if response.status_code != 200 or not isinstance(identity, str) or not identity:
        raise HTTPException(502, detail='Unable to communicate with Zoom.')
    return identity


async def check_zoom_access(pool, client, user_id):
    """Return access_token and issuer_user_id, refreshing when one minute or less remains."""
    async with pool.connection() as connection:
        credential = await load_credential(connection, user_id, 'zoom')
    if credential is None:
        raise HTTPException(403, detail='Zoom authorization required.')
    if credential['access_token_expires_at'] > datetime.now(UTC) + timedelta(minutes=1):
        return dict(access_token=credential['access_token'], issuer_user_id=credential['issuer_user_id'])
    return await refresh_zoom_tokens(pool, client, user_id)


async def refresh_zoom_tokens(pool, client, user_id):
    """Refresh and commit shared credentials, returning access_token and issuer_user_id.

    Explicit calls refresh regardless of expiration. Definite refresh rejection
    deletes the shared group before raising 403; other failures preserve credentials.
    """
    async with pool.connection() as connection:
        credential = await load_credential(connection, user_id, 'zoom')
    if credential is None:
        raise HTTPException(403, detail='Zoom authorization required.')
    # issuer_user_id identifies the shared Zoom account, not an Ingenious user.
    issuer_user_id = credential['issuer_user_id']
    async with pool.connection() as connection:
        # Read the current pair under the lock before sending a rotating refresh token.
        credentials = await lock_issuer_credentials(connection, 'zoom', issuer_user_id)
        credential = next((row for row in credentials if row['user_id'] == user_id), None)
        if credential is None:
            raise HTTPException(403, detail='Zoom authorization required.')
        tokens = await _exchange_zoom_refresh_token(client, credential['refresh_token'])
        if tokens is None:
            await delete_issuer_credentials(connection, 'zoom', issuer_user_id)
            access_token = None
        else:
            await update_issuer_credentials(connection, 'zoom', issuer_user_id, tokens)
            access_token = tokens['access_token']
    # Raising within the connection context would roll back shared revocation.
    if access_token is None:
        raise HTTPException(403, detail='Zoom authorization required.')
    return dict(access_token=access_token, issuer_user_id=issuer_user_id)


async def connect_zoom(pool, client, user_id, code):
    """Exchange and verify a code, then atomically upsert the actor and replace shared tokens."""
    tokens = await exchange_zoom_code(client, code)
    issuer_user_id = await load_zoom_user_id(client, tokens['access_token'])
    try:
        async with pool.connection() as connection:
            await lock_issuer_credentials(connection, 'zoom', issuer_user_id)
            await upsert_credential(connection, user_id, 'zoom', issuer_user_id, tokens)
            await update_issuer_credentials(connection, 'zoom', issuer_user_id, tokens)
    except ForeignKeyViolation as error:
        if error.diag.constraint_name != 'credentials_user_id_fkey':
            raise
        raise HTTPException(422, detail='User not found.') from None
