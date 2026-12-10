"""Discover the native tools defined in the backend chat toolbox."""

from functools import cache
from importlib import import_module
from pathlib import Path
from pkgutil import iter_modules
import tomllib

from langchain_core.tools import BaseTool
import toolbox


TOOLBOX_CONFIG = Path(__file__).resolve().parents[2] / 'toolbox.toml'


@cache
def load_tool_call_limits(path=TOOLBOX_CONFIG) -> dict[str, int]:
    """Load the per-run limit for each configured tool."""
    with Path(path).open('rb') as source:
        config = tomllib.load(source)
    limits = config.get('call_limits')
    if config.keys() != {'call_limits'} or not isinstance(limits, dict):
        raise ValueError('Toolbox configuration requires a call_limits table.')
    for name, limit in limits.items():
        if not name.strip() or type(limit) is not int or limit < 1:
            raise ValueError(f'Tool call limit for {name!r} must be a positive integer.')
    return limits


@cache
def build_tools() -> tuple[BaseTool, ...]:
    """Load public chat tool modules once and reject duplicate tool names."""
    tools = {}
    modules = iter_modules(toolbox.__path__, f'{toolbox.__name__}.')
    for entry in sorted(modules, key=lambda module: module.name):
        if entry.ispkg or entry.name.rsplit('.', 1)[1].startswith('_'):
            continue
        module = import_module(entry.name)
        for candidate in vars(module).values():
            if not isinstance(candidate, BaseTool):
                continue
            implementation = getattr(candidate, 'coroutine', None) or getattr(candidate, 'func', None)
            if getattr(implementation, '__module__', None) != module.__name__:
                continue
            if candidate.name in tools:
                raise ValueError(f'Duplicate chat tool name: {candidate.name}.')
            tools[candidate.name] = candidate
    return tuple(tools.values())
