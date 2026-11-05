# Routing uses standard-library configuration and never constructs provider clients.
import math
import os
from pathlib import Path
# A fresh draw per entry avoids process-wide rotation or provider health state.
from random import random
import tomllib

# Resolve configuration independently of the process working directory.
RUNNERS_CONFIG = Path(__file__).with_name('runners.toml')


# Validate constructor fields before resolving any backend credential references.
def load_runners(path=RUNNERS_CONFIG):
    with Path(path).open('rb') as source:
        definitions = tomllib.load(source).get('runners')
    # An empty or malformed deployment must fail before accepting requests.
    if not definitions or not isinstance(definitions, list):
        raise ValueError('A nonempty runners array is required.')
    active = []
    for definition in definitions:  # Each configured model remains its own candidate.
        if not isinstance(definition, dict):
            raise ValueError('Runner entries must be tables.')
        # These names select native integrations; arbitrary endpoint fields are forbidden.
        provider = definition.get('model_provider')
        # Preserve provider-native token spelling and retry configuration.
        options = {'max_completion_tokens'} if provider == 'nvidia' else {
            'max_tokens', 'max_retries'
        }
        fields = {'model_provider', 'model', 'api_key_env', 'weight'} | options
        # Unknown options must not be forwarded to a native provider as model kwargs.
        if definition.keys() != fields:
            raise ValueError('Runner fields do not match the native constructor contract.')
        if any(not isinstance(definition[name], str) or not definition[name].strip()
               for name in ('model_provider', 'model', 'api_key_env')):
            # Do not include malformed configuration content in the failure message.
            raise ValueError('Provider names, models, and API-key environment-variable names must be nonblank strings.')
        weight = definition['weight']
        if type(weight) not in (int, float) or not 0 <= weight <= 1:
            raise ValueError('Runner weight must be a finite number from zero to one.')
        # Boolean values must not silently satisfy integer token/retry settings.
        if any(type(definition[name]) is not int or
               definition[name] < (0 if name == 'max_retries' else 1)
               for name in options):
            raise ValueError('Runner token or retry setting is invalid.')
        # Missing keys disable entries; resolved values stay in backend memory only.
        key = os.environ.get(definition['api_key_env'])
        if key:
            active.append(dict(definition, api_key=key))
    if not active:  # Startup cannot proceed without an active hosted candidate.
        raise ValueError('No active runners are configured.')
    return active


# Exponential scores implement the tutorial's weighted ordering without mutation.
def order_runners(runners):
    return sorted(runners, key=lambda runner: -math.log(1 - random()) /
                  max(runner['weight'], 1e-9))  # Zero retains near-zero priority.
