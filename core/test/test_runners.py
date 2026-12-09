"""Check the single model configuration without provider or network calls."""

import json

import pytest


def config(tmp_path, *, model='deepseek-flash', text=None):
    path = tmp_path / 'runner.toml'
    options = dict(model_provider='openai', model=model, base_url='https://api.deepseek.com',
                   use_responses_api=True, max_tokens=4192, max_retries=0,
                   api_key_env='INGENIOUS_TEST_KEY')
    path.write_text(text if text is not None else '[runner]\n' + '\n'.join(
        f'{name} = {json.dumps(value)}' for name, value in options.items()))
    return path


def test_loads_model_from_file_with_selected_effort(modules, tmp_path, monkeypatch, canary):
    monkeypatch.setenv('INGENIOUS_TEST_KEY', canary)
    module = modules('runners')
    path = config(tmp_path, model='configured-model')
    low = module.load_runner(path)
    high = module.load_runner(path, reasoning_effort='high')
    assert low['model'] == high['model'] == 'configured-model'
    assert low['reasoning_effort'] == 'low' and high['reasoning_effort'] == 'high'
    assert low['api_key'] == high['api_key'] == canary
    assert low['api_key_env'] == high['api_key_env'] == 'INGENIOUS_TEST_KEY'


@pytest.mark.parametrize('text', [
    '', 'runners = []', '[runner]\nmodel = "x"',
    '[runner]\nmodel = "x"\n[other]\nmodel = "y"',
    '[runner]\nmodel = "x"\n[runner]\nmodel = "y"',
])
def test_rejects_missing_or_multiple_models(modules, tmp_path, text):
    with pytest.raises(Exception):
        modules('runners').load_runner(config(tmp_path, text=text))


@pytest.mark.parametrize('field,value', [
    ('model', ''), ('model_provider', 1), ('base_url', ''), ('api_key_env', ''),
    ('use_responses_api', 'yes'), ('max_tokens', 0), ('max_tokens', True),
    ('max_retries', -1), ('max_retries', False), ('api_key', 'raw'),
])
def test_rejects_invalid_runner_options(modules, tmp_path, monkeypatch, canary, field, value):
    monkeypatch.setenv('INGENIOUS_TEST_KEY', canary)
    path = config(tmp_path)
    lines = path.read_text().splitlines()
    lines = [f'{field} = {json.dumps(value)}' if line.startswith(f'{field} = ') else line
             for line in lines]
    if field == 'api_key':
        lines.append(f'{field} = {json.dumps(value)}')
    path.write_text('\n'.join(lines))
    with pytest.raises(ValueError):
        modules('runners').load_runner(path)


@pytest.mark.parametrize('effort', [None, '', 'medium', 'max'])
def test_rejects_unsupported_effort(modules, tmp_path, effort):
    with pytest.raises(ValueError, match='reasoning_effort'):
        modules('runners').load_runner(config(tmp_path), reasoning_effort=effort)


@pytest.mark.parametrize('value', [None, '', '  '])
def test_requires_configured_api_key(modules, tmp_path, monkeypatch, value):
    monkeypatch.delenv('INGENIOUS_TEST_KEY', raising=False)
    if value is not None:
        monkeypatch.setenv('INGENIOUS_TEST_KEY', value)
    with pytest.raises(ValueError, match='API key'):
        modules('runners').load_runner(config(tmp_path))


def test_missing_file(modules, tmp_path):
    with pytest.raises(OSError):
        modules('runners').load_runner(tmp_path / 'absent.toml')
