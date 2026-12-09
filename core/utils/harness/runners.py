"""Load the single configured chat model with request-specific reasoning effort."""

import os
from pathlib import Path
import tomllib


RUNNER_CONFIG = Path(__file__).resolve().parents[2] / 'runner.toml'


def load_runner(path=RUNNER_CONFIG, *, reasoning_effort='low'):
    """Resolve the configured model and its API key for the selected reasoning effort."""
    if reasoning_effort not in ('low', 'high'):
        raise ValueError('reasoning_effort must be low or high.')
    with Path(path).open('rb') as source:
        configuration = tomllib.load(source)
    if configuration.keys() != {'runner'} or not isinstance(configuration['runner'], dict):
        raise ValueError('A single runner table is required.')

    runner = configuration['runner']
    fields = {'model_provider', 'model', 'base_url', 'use_responses_api',
              'max_tokens', 'max_retries', 'api_key_env'}
    if runner.keys() != fields:
        raise ValueError('Runner fields do not match the model constructor contract.')
    if any(not isinstance(runner[name], str) or not runner[name].strip()
           for name in ('model_provider', 'model', 'base_url', 'api_key_env')):
        raise ValueError('Runner names and URL must be nonblank strings.')
    if (type(runner['use_responses_api']) is not bool or
            type(runner['max_tokens']) is not int or runner['max_tokens'] < 1 or
            type(runner['max_retries']) is not int or runner['max_retries'] < 0):
        raise ValueError('Runner options are invalid.')

    key = os.environ.get(runner['api_key_env'])
    if not key or not key.strip():
        raise ValueError('Runner API key is not configured.')
    return dict(runner, api_key=key, reasoning_effort=reasoning_effort)


# The weighted order_runners function is inactive with one configured model.
# def order_runners(runners):
#     """Return a fresh weighted ordering without changing the configured runner entries."""
#     return sorted(runners, key=lambda runner: (
#         runner['model_provider'] != 'openai' or runner['model'] != 'deepseek-flash',
#         -math.log(1 - random()) / max(runner['weight'], 1e-9)))
