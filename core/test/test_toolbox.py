"""Discover locally defined tools and keep request context out of the catalog."""

from importlib import import_module

import pytest

from utils.harness import toolbox


@pytest.fixture
def package(tmp_path, monkeypatch):
    directory = tmp_path / f'fixture_chat_tools_{tmp_path.name}'
    directory.mkdir()
    (directory / '__init__.py').touch()
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setattr(toolbox, 'toolbox', import_module(directory.name))
    toolbox.build_tools.cache_clear()
    try:
        yield directory
    finally:
        toolbox.build_tools.cache_clear()


def test_discovers_new_local_tool_and_ignores_imported_tools(package):
    (package / 'discovered.py').write_text('''
from langchain.tools import tool
from utils.harness.summary import summary_submission

def helper():
    return "internal"

@tool
async def registered() -> str:
    """Return a synthetic result."""
    return helper()
''', encoding='utf-8')
    (package / '_private.py').write_text("raise AssertionError('Private modules are not loaded.')\n", encoding='utf-8')
    loaded = toolbox.build_tools()
    assert [item.name for item in loaded] == ['registered']
    assert toolbox.build_tools() is loaded


def test_duplicate_tool_names_fail_at_load_time(package):
    source = '''
from langchain.tools import tool

@tool
async def duplicate() -> str:
    """Return a synthetic result."""
    return "duplicate"
'''
    for filename in ('first.py', 'second.py'):
        (package / filename).write_text(source, encoding='utf-8')
    with pytest.raises(ValueError, match='Duplicate chat tool name: duplicate'):
        toolbox.build_tools()
