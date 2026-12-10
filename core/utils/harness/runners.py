"""Build chat models from configuration and environment variables."""

from pathlib import Path
import tomllib
from typing import Literal

from langchain.chat_models import init_chat_model
from utils.common.settings import secret


RUNNER_CONFIG = Path(__file__).resolve().parents[2] / 'runner.toml'


def load_runner(path=RUNNER_CONFIG, *, profile: Literal['chat', 'summary'] = 'chat'):
    """Create one model for the selected application profile."""
    if profile not in ('chat', 'summary'):
        raise ValueError('Runner profile must be chat or summary.')
    with Path(path).open('rb') as source:
        configuration = tomllib.load(source)
    runner = configuration.get('runner')
    if configuration.keys() != {'runner'} or not isinstance(runner, dict):
        raise ValueError('A single runner table is required.')
    if runner.keys() - {'model_provider', 'model', 'options', 'env', 'chat', 'summary'}:
        raise ValueError('Unknown runner field. Put model options in the options or profile table.')

    provider = runner.get('model_provider')
    model = runner.get('model')
    if any(not isinstance(value, str) or not value.strip() for value in (provider, model)):
        raise ValueError('Runner model_provider and model must be nonblank strings.')

    common, overrides, env = (runner.get(name, {}) for name in ('options', profile, 'env'))
    if any(not isinstance(table, dict) for table in (common, overrides, env)):
        raise ValueError('Runner options, profile, and env must be TOML tables.')

    options = common | overrides
    if {'model', 'model_provider'} & (options.keys() | env.keys()):
        raise ValueError('Set model and model_provider directly in the runner table.')
    if options.keys() & env.keys():
        raise ValueError('Environment-backed options must be supplied only through runner.env.')

    for option, variable in env.items():
        if not isinstance(variable, str) or not variable.strip():
            raise ValueError(f'Runner environment variable name for {option} is invalid.')
        value = secret(variable)
        if not value or not value.strip():
            raise ValueError(f'Runner environment variable {variable} is not configured.')
        options[option] = value

    return init_chat_model(model=model, model_provider=provider, **options)
