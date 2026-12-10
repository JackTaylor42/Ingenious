"""Read public defaults, deployment overrides, and local credentials."""

from functools import cache
from ipaddress import ip_address
import os
from pathlib import Path
import sys
import tomllib


CORE_DIRECTORY = Path(__file__).resolve().parents[2]


def read_toml(path, *, optional=False):
    try:
        with path.open('rb') as source:
            return tomllib.load(source)
    except FileNotFoundError:
        if optional:
            return {}
        raise
    except (OSError, tomllib.TOMLDecodeError):
        raise ValueError(f'Unable to read {path.name}.') from None


@cache
def load_settings():
    defaults = read_toml(CORE_DIRECTORY / 'config.toml')
    return defaults | read_toml(CORE_DIRECTORY / 'config.local.toml', optional=True)


@cache
def load_secrets():
    return read_toml(CORE_DIRECTORY / '.secret.toml', optional=True)


def setting(name):
    """Read a public setting, honoring explicit environment overrides."""
    return os.environ[name] if name in os.environ else load_settings().get(name, '')


def secret(name):
    value = os.environ[name] if name in os.environ else load_secrets().get(name, '')
    if not isinstance(value, str):
        raise ValueError(f'{name} must be a string.')
    return value


def integer_setting(name, *, minimum=1, maximum=None):
    value = setting(name)
    if isinstance(value, str):
        value = int(value) if value.isascii() and value.isdecimal() else None
    if type(value) is not int or value < minimum or (maximum is not None and value > maximum):
        raise ValueError(f'{name} is outside its supported integer range.')
    return value


def path_setting(name):
    value = setting(name)
    if not isinstance(value, str):
        raise ValueError(f'{name} must be a path string.')
    return CORE_DIRECTORY / value if value.strip() else None


def test_database_dsn():
    """Keep database tests on a separately named PostgreSQL database."""
    from psycopg.conninfo import conninfo_to_dict

    dsn = setting('TEST_DATABASE_DSN')
    database = conninfo_to_dict(dsn).get('dbname')
    application = conninfo_to_dict(setting('DATABASE_DSN')).get('dbname')
    if not database or database in (application, 'postgres', 'template0', 'template1'):
        raise ValueError('TEST_DATABASE_DSN must name a separate test database.')
    return dsn


def zoom_redirect_url():
    public_ip = setting('SERVER_IP')
    if not public_ip:
        # Existing deployments can supply their former callback during cutover.
        return os.environ.get('ZOOM_REDIRECT_URL', '')
    address = ip_address(public_ip)
    if address.is_unspecified or address.is_loopback:
        raise ValueError('SERVER_IP must be the public address used by Zoom.')
    host = f'[{address}]' if address.version == 6 else str(address)
    port = integer_setting('HTTPS_PORT', maximum=65535)
    origin = f'https://{host}' if port == 443 else f'https://{host}:{port}'
    return origin + '/oauth/zoom/callback'


if __name__ == '__main__':
    # Shell launchers capture these non-secret values without exporting TOML as shell code.
    name, = sys.argv[1:]
    if name in ('TLS_CERTIFICATE', 'TLS_PRIVATE_KEY'):
        value = path_setting(name)
        if value is None:
            raise SystemExit(f'{name} must be configured.')
    elif name in ('HTTPS_PORT', 'LOCAL_PORT'):
        value = integer_setting(name, maximum=65535)
    else:
        raise SystemExit('Unsupported startup setting.')
    print(value)
