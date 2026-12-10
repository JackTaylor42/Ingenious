"""Check portable configuration without reading the operator's files."""

from pathlib import Path
from types import SimpleNamespace

import pytest

from utils.common import settings
from utils.db import setup


@pytest.fixture
def configuration(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, 'CORE_DIRECTORY', tmp_path)
    for reader in (settings.load_settings, settings.load_secrets):
        reader.cache_clear()
    for name in ('DATABASE_DSN', 'TEST_DATABASE_DSN', 'TLS_CERTIFICATE', 'TLS_PRIVATE_KEY', 'HTTPS_PORT', 'SERVER_IP',
                 'ZOOM_CLIENT_SECRET', 'ZOOM_REDIRECT_URL'):
        monkeypatch.delenv(name, raising=False)
    (tmp_path / 'config.toml').write_text(
        'DATABASE_DSN = "dbname=application"\nTEST_DATABASE_DSN = "dbname=isolated_tests"\n'
        'HTTPS_PORT = 443\n', encoding='utf-8')
    yield tmp_path
    for reader in (settings.load_settings, settings.load_secrets):
        reader.cache_clear()


def test_layers_paths_and_secrets(configuration, monkeypatch):
    (configuration / 'config.local.toml').write_text(
        'HTTPS_PORT = 8443\nTLS_CERTIFICATE = "tls/fullchain.pem"\n', encoding='utf-8')
    (configuration / 'secret.toml').write_text('ZOOM_CLIENT_SECRET = "fixture-value"\n', encoding='utf-8')
    monkeypatch.chdir(configuration.parent)
    assert settings.path_setting('TLS_CERTIFICATE') == configuration / 'tls/fullchain.pem'
    assert settings.integer_setting('HTTPS_PORT') == 8443
    assert settings.setting('ZOOM_CLIENT_SECRET') == ''
    assert settings.secret('ZOOM_CLIENT_SECRET') == 'fixture-value'
    monkeypatch.setenv('ZOOM_CLIENT_SECRET', 'environment-fixture')
    assert settings.secret('ZOOM_CLIENT_SECRET') == 'environment-fixture'
    monkeypatch.setenv('HTTPS_PORT', '9443')
    assert settings.integer_setting('HTTPS_PORT') == 9443
    monkeypatch.setenv('TLS_CERTIFICATE', '/absolute/fullchain.pem')
    assert settings.path_setting('TLS_CERTIFICATE') == Path('/absolute/fullchain.pem')


@pytest.mark.parametrize(('ip', 'port', 'origin'), [
    ('203.0.113.10', 443, 'https://203.0.113.10'),
    ('2001:db8::10', 8443, 'https://[2001:db8::10]:8443'),
])
def test_zoom_callback_uses_public_ip_and_https_port(configuration, monkeypatch, ip, port, origin):
    (configuration / 'config.local.toml').write_text(f'SERVER_IP = "{ip}"\nHTTPS_PORT = {port}\n')
    monkeypatch.setenv('ZOOM_REDIRECT_URL', 'https://previous.example.test/oauth/zoom/callback')
    assert settings.zoom_redirect_url() == f'{origin}/oauth/zoom/callback'


@pytest.mark.parametrize('ip', ['127.0.0.1', '0.0.0.0', 'http://example.test'])
def test_zoom_callback_rejects_bind_addresses_and_urls(configuration, monkeypatch, ip):
    monkeypatch.setenv('SERVER_IP', ip)
    with pytest.raises(ValueError):
        settings.zoom_redirect_url()


def test_test_database_cannot_target_application_or_maintenance_database(configuration, monkeypatch):
    assert settings.test_database_dsn() == 'dbname=isolated_tests'
    for database in ('application', 'postgres', 'template0'):
        monkeypatch.setenv('TEST_DATABASE_DSN', f'dbname={database}')
        with pytest.raises(ValueError, match='separate test database'):
            settings.test_database_dsn()


def test_database_lifecycle_uses_configured_target(configuration, monkeypatch):
    monkeypatch.setenv('DATABASE_DSN', "host=localhost dbname=local_app user=operator password='fixture value'")
    calls = []

    def run(args, **kwargs):
        calls.append((args, kwargs))
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(setup.subprocess, 'run', run)
    for operation in ('create', 'delete'):
        assert setup.main(operation) == 0
        args, kwargs = calls[-1]
        assert '--dbname=postgres' in args and '--set=database_name=local_app' in args
        assert args[-1].endswith(f'/db/{operation}.sql')
        assert 'fixture value' not in ' '.join(args)
        assert kwargs['env']['PGPASSWORD'] == 'fixture value'


def test_tls_paths_require_local_configuration(configuration):
    for name in ('TLS_CERTIFICATE', 'TLS_PRIVATE_KEY'):
        assert name not in settings.read_toml(Path(__file__).resolve().parents[1] / 'config.toml')
        assert settings.path_setting(name) is None
