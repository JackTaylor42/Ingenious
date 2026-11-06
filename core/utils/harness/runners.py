"""Validate backend runner configuration and produce weighted candidate orders."""

import math
import os
from pathlib import Path
from random import random
import tomllib


RUNNERS_CONFIG = Path(__file__).with_name('runners.toml')


def load_runners(path=RUNNERS_CONFIG):
    """Validate native provider options and resolve active API-key references."""
    with Path(path).open('rb') as source:
        definitions = tomllib.load(source).get('runners')

    if not definitions or not isinstance(definitions, list):
        raise ValueError('A nonempty runners array is required.')
    active = []
    for definition in definitions:
        if not isinstance(definition, dict):
            raise ValueError('Runner entries must be tables.')

        provider = definition.get('model_provider')

        options = {'max_completion_tokens'} if provider == 'nvidia' else {
            'max_tokens', 'max_retries'
        }
        fields = {'model_provider', 'model', 'api_key_env', 'weight'} | options

        if definition.keys() != fields:
            raise ValueError('Runner fields do not match the native constructor contract.')
        if any(not isinstance(definition[name], str) or not definition[name].strip()
               for name in ('model_provider', 'model', 'api_key_env')):
            raise ValueError('Provider names, models, and API-key environment-variable names must be nonblank strings.')
        weight = definition['weight']
        if type(weight) not in (int, float) or not 0 <= weight <= 1:
            raise ValueError('Runner weight must be a finite number from zero to one.')

        if any(type(definition[name]) is not int or
               definition[name] < (0 if name == 'max_retries' else 1)
               for name in options):
            raise ValueError('Runner token or retry setting is invalid.')

        # key is the resolved API credential; only its environment-variable name is configured.
        key = os.environ.get(definition['api_key_env'])
        if key:
            active.append(dict(definition, api_key=key))
    if not active:
        raise ValueError('No active runners are configured.')
    return active


def order_runners(runners):
    """Return a fresh weighted ordering without changing the configured runner entries."""
    # Exponential draws give weighted sampling without replacement; epsilon retains zero-weight entries.
    return sorted(runners, key=lambda runner: -math.log(1 - random()) /
                  max(runner['weight'], 1e-9))
