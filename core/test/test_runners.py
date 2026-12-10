"""Verify configuration and provider option forwarding without model traffic."""

from unittest.mock import Mock

import pytest


CONFIG = """
[runner]
model_provider = "configured-provider"
model = "configured-model"
"""


def config(tmp_path, text=CONFIG):
    path = tmp_path / 'runner.toml'
    path.write_text(text)
    return path


def test_loads_profile_options_and_resolves_named_environment(modules, tmp_path, monkeypatch, canary):
    monkeypatch.setenv('INGENIOUS_TEST_KEY', canary)
    module = modules('runners')
    construct = Mock(side_effect=[object(), object()])
    monkeypatch.setattr(module, 'init_chat_model', construct)
    path = config(tmp_path, CONFIG + """
[runner.options]
temperature = 0.5
arbitrary_provider_option = 123

[runner.env]
custom_credential = "INGENIOUS_TEST_KEY"

[runner.chat]
temperature = 0.2

[runner.summary]
reasoning_effort = "high"
""")
    chat = module.load_runner(path)
    summary = module.load_runner(path, profile='summary')
    assert chat is not summary
    common = dict(model='configured-model', model_provider='configured-provider',
                  arbitrary_provider_option=123, custom_credential=canary)
    assert [call.kwargs for call in construct.call_args_list] == [
        common | dict(temperature=0.2),
        common | dict(temperature=0.5, reasoning_effort='high'),
    ]


def test_runner_without_optional_tables_forwards_only_model_identity(modules, tmp_path, monkeypatch):
    module = modules('runners')
    construct = Mock()
    monkeypatch.setattr(module, 'init_chat_model', construct)
    assert module.load_runner(config(tmp_path)) is construct.return_value
    construct.assert_called_once_with(model='configured-model', model_provider='configured-provider')


@pytest.mark.parametrize('text', [
    '', 'runners = []', '[runner]\nmodel = "x"', CONFIG + '\n[other]\nmodel = "y"',
    CONFIG + '\nuse_responses_api = true', CONFIG + '\noptions = []',
    CONFIG + '\n[runner.options]\nmodel = "override"',
    CONFIG + '\n[runner.env]\nmodel_provider = "UNUSED"',
    CONFIG + '\n[runner.env]\napi_key = ""',
    CONFIG + '\n[runner.options]\napi_key = "fixture"\n[runner.env]\napi_key = "INGENIOUS_TEST_KEY"',
])
def test_rejects_invalid_configuration_before_construction(modules, tmp_path, monkeypatch, text):
    module = modules('runners')
    construct = Mock()
    monkeypatch.setattr(module, 'init_chat_model', construct)
    with pytest.raises(ValueError):
        module.load_runner(config(tmp_path, text))
    construct.assert_not_called()


@pytest.mark.parametrize('value', [None, '', '  '])
def test_requires_named_environment_value(modules, tmp_path, monkeypatch, value):
    monkeypatch.delenv('INGENIOUS_TEST_KEY', raising=False)
    if value is not None:
        monkeypatch.setenv('INGENIOUS_TEST_KEY', value)
    path = config(tmp_path, CONFIG + '\n[runner.env]\ncustom_credential = "INGENIOUS_TEST_KEY"')
    with pytest.raises(ValueError, match='INGENIOUS_TEST_KEY'):
        modules('runners').load_runner(path)


def test_missing_file(modules, tmp_path):
    with pytest.raises(OSError):
        modules('runners').load_runner(tmp_path / 'absent.toml')
