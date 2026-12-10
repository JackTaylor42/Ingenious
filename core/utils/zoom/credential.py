"""Exchange Zoom OAuth tokens and coordinate shared account credentials."""

from datetime import UTC, datetime, timedelta
import httpx
from fastapi import HTTPException
from psycopg.errors import ForeignKeyViolation
from utils.common.settings import secret, zoom_redirect_url
from utils.db.credentials import (load_credential, lock_issuer_credentials, upsert_credential,
                                  update_issuer_credentials, delete_issuer_credentials)


async def exchange_zoom_code(client, code):
    """Exchange a code to return access token, refresh token, and expiration time."""
    # Load and check Zoom client env variables.
    client_id = secret('ZOOM_CLIENT_ID')
    client_secret = secret('ZOOM_CLIENT_SECRET')
    try:
        redirect_url = zoom_redirect_url()
    except ValueError:
        raise HTTPException(500, detail='Zoom callback address is invalid.') from None
    for name, value in (
        ('ZOOM_CLIENT_ID', client_id),
        ('ZOOM_CLIENT_SECRET', client_secret),
        ('ZOOM_REDIRECT_URL', redirect_url),
    ):
        if not value.strip():
            raise HTTPException(500, detail=f'Missing or empty environment variable: {name}.')

    # Create started_at earlier to make sure stored expiration no later than actual expiration time.
    started_at = datetime.now(UTC)

    # user the client variables and authentication code from the from end to get authentication tokens.
    try:
        response = await client.post(
            'https://zoom.us/oauth/token', auth=httpx.BasicAuth(client_id, client_secret),
            data=dict(grant_type='authorization_code', code=code, redirect_uri=redirect_url),
        )
    # Error handling before getting the token payload.
    except httpx.TimeoutException:
        raise HTTPException(504, detail='Zoom request timed out.') from None
    except (httpx.InvalidURL, httpx.UnsupportedProtocol, httpx.LocalProtocolError, ValueError):
        raise HTTPException(500, detail='Invalid Zoom client request.') from None
    except httpx.RequestError as error:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    try:
        payload = response.json()
    except ValueError:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    if not isinstance(payload, dict):
        raise HTTPException(502, detail='Unable to communicate with Zoom.')
    error = payload.get('error')
    # Wrong authentication code.
    if response.status_code == 400 and error == 'invalid_grant':
        raise HTTPException(422, detail='Zoom authorization code is invalid or expired.')
    # Wrong client information.
    if response.status_code == 400 and error in ('invalid_client', 'unsupported_grant_type'):
        raise HTTPException(500, detail='Invalid Zoom client request.')
    
    # Extract token and expiration time.
    access_token, refresh_token, expires_in = (payload.get(name) for name in ('access_token', 'refresh_token', 'expires_in'))
    # Handle a general error.
    if (response.status_code != 200 or 'error' in payload or not isinstance(access_token, str) or not access_token or
            not isinstance(refresh_token, str) or not refresh_token or type(expires_in) is not int or expires_in <= 0):
        raise HTTPException(502, detail='Unable to communicate with Zoom.')
    try:
        expires_at = started_at + timedelta(seconds=expires_in)
    # Wrong expiration value.
    except OverflowError:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    return dict(access_token=access_token, refresh_token=refresh_token, access_token_expires_at=expires_at)


async def _exchange_zoom_refresh_token(client, refresh_token):
    """Refresh a complete token pair, returning None only for definite refresh rejection."""
    # Load and check Zoom client env variables.
    client_id = secret('ZOOM_CLIENT_ID')
    client_secret = secret('ZOOM_CLIENT_SECRET')
    for name, value in (
        ('ZOOM_CLIENT_ID', client_id),
        ('ZOOM_CLIENT_SECRET', client_secret),
    ):
        if not value.strip():
            raise HTTPException(500, detail=f'Missing or empty environment variable: {name}.')

    # Create started_at earlier to make sure stored expiration no later than actual expiration time.
    started_at = datetime.now(UTC)

    # Refresh using the refresh token.
    try:
        response = await client.post(
            'https://zoom.us/oauth/token', auth=httpx.BasicAuth(client_id, client_secret),
            data=dict(grant_type='refresh_token', refresh_token=refresh_token),
        )
    # Error handling before getting the new token payload.
    except httpx.TimeoutException:
        raise HTTPException(504, detail='Zoom request timed out.') from None
    except (httpx.InvalidURL, httpx.UnsupportedProtocol, httpx.LocalProtocolError, ValueError):
        raise HTTPException(500, detail='Invalid Zoom client request.') from None
    except httpx.RequestError:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    try:
        payload = response.json()
    except ValueError:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    if not isinstance(payload, dict):
        raise HTTPException(502, detail='Unable to communicate with Zoom.')
    error = payload.get('error')
    # Leave handling a invalid refresh token to the caller func.
    if response.status_code == 400 and error == 'invalid_grant':
        return None
    if response.status_code == 400 and error in ('invalid_client', 'unsupported_grant_type'):
        raise HTTPException(500, detail='Invalid Zoom client request.')

    # Extract the new tokens
    access_token, refresh_token, expires_in = (payload.get(name) for name in ('access_token', 'refresh_token', 'expires_in'))
    # General error and type error handling.
    if (response.status_code != 200 or 'error' in payload or not isinstance(access_token, str) or not access_token or
            not isinstance(refresh_token, str) or not refresh_token or type(expires_in) is not int or expires_in <= 0):
        raise HTTPException(502, detail='Unable to communicate with Zoom.')
    try:
        expires_at = started_at + timedelta(seconds=expires_in)
    # One handling of wrong expiration time.
    except OverflowError:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    return dict(access_token=access_token, refresh_token=refresh_token, access_token_expires_at=expires_at)


async def load_zoom_user_id(client, access_token):
    """Return the provider-verified user ID from /users/me."""
    try:
        response = await client.get('https://api.zoom.us/v2/users/me',
                                    headers={'Authorization': 'Bearer ' + access_token})
    except httpx.TimeoutException:
        raise HTTPException(504, detail='Zoom request timed out.') from None
    except (httpx.RequestError, httpx.InvalidURL, ValueError):
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None

    # Parse and verify payload.
    try:
        payload = response.json()
    except ValueError:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    # A 401 status code with a 124 payload code returned by Zoom APIs means invalid access token.
    if (response.status_code == 401 and isinstance(payload, dict) and
            type(payload.get('code')) is int and payload['code'] == 124):
        raise HTTPException(403, detail='Zoom authorization required.')
    
    # Extract the Zoom user ID.
    identity = payload.get('id') if isinstance(payload, dict) else None
    if response.status_code != 200 or not isinstance(identity, str) or not identity:
        raise HTTPException(502, detail='Unable to communicate with Zoom.')
    return identity


async def check_zoom_access(pool, client, user_id):
    """Return Zoom access_token and issuer_user_id, refreshing when one minute or less remains before expiration."""
    async with pool.connection() as connection:
        credential = await load_credential(connection, user_id, 'zoom')
    if credential is None:
        raise HTTPException(403, detail='Zoom authorization required.')
    
    # Return directly if more than 1 minute until expiration.
    if credential['access_token_expires_at'] > datetime.now(UTC) + timedelta(minutes=1):
        return dict(access_token=credential['access_token'], issuer_user_id=credential['issuer_user_id'])
    # Refresh on < 1 minute before it expires.
    return await refresh_zoom_tokens(pool, client, user_id)


async def refresh_zoom_tokens(pool, client, user_id):
    """
    Refresh and commit credentials, returning access_token and issuer_user_id.
    Definite refresh rejection deletes the shared group before raising 403; other failures preserve credentials.
    """
    async with pool.connection() as connection:
        credential = await load_credential(connection, user_id, 'zoom')
    if credential is None:
        raise HTTPException(403, detail='Zoom authorization required.')
    # issuer_user_id identifies the user ID used by Zoom, not an Ingenious user ID.
    issuer_user_id = credential['issuer_user_id']
    async with pool.connection() as connection:
        # Lock the credentials of this issuer_user_id to prevent concurrent refreshing.
        credentials = await lock_issuer_credentials(connection, 'zoom', issuer_user_id)
        # Check if any of the returned credential rows has the user ID as input. If not, the user is not authorized to refresh.
        credential = next((row for row in credentials if row['user_id'] == user_id), None)
        if credential is None:
            raise HTTPException(403, detail='Zoom authorization required.')

        # Call helper to refresh the tokens.
        tokens = await _exchange_zoom_refresh_token(client, credential['refresh_token'])
        # Delete credential rows if None is returned (refresh token is invalid).
        # Update all matching rows if new tokens are returned.
        if tokens is None:
            await delete_issuer_credentials(connection, 'zoom', issuer_user_id)
            access_token = None
        else:
            await update_issuer_credentials(connection, 'zoom', issuer_user_id, tokens)
            access_token = tokens['access_token']
    # Raising within the connection context would roll back shared revocation. Wait until transaction finish to raise.
    if access_token is None:
        raise HTTPException(403, detail='Zoom authorization required.')
    return dict(access_token=access_token, issuer_user_id=issuer_user_id)


async def connect_zoom(pool, client, user_id, code):
    """Exchange and verify a code, then atomically upsert the actor and replace shared tokens."""
    # Get the token and the issuer_id. Unfortunately Zoom doesn't return its user ID upon token exchange.
    tokens = await exchange_zoom_code(client, code)
    issuer_user_id = await load_zoom_user_id(client, tokens['access_token'])

    # Update the db
    try:
        async with pool.connection() as connection:
            # Lock the rows using this Zoom user ID and update.
            await lock_issuer_credentials(connection, 'zoom', issuer_user_id)
            # Insert/update the user's new credential row first.
            await upsert_credential(connection, user_id, 'zoom', issuer_user_id, tokens)
            # Update other existing credentials of other Ingenious users that uses the same Zoom user ID.
            await update_issuer_credentials(connection, 'zoom', issuer_user_id, tokens)
    except ForeignKeyViolation as error:
        # Only raise 'User not found' on user ID foreign key violation and keep original error if not.
        if error.diag.constraint_name == 'credentials_user_id_fkey':
            raise HTTPException(422, detail='User not found.') from None
        raise
