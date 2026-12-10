"""Shared RAG contract data and external-boundary doubles; no replacement retrieval logic."""
import asyncio
import importlib
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock
from zoneinfo import ZoneInfo

import pytest

from support import Database


MODULES = {
    'chunking': 'utils.search.chunking', 'embedding': 'utils.search.embedding',
    'keyword': 'utils.search.keyword', 'indexing': 'utils.search.indexing',
    'retrieval': 'utils.search.retrieval', 'chunks': 'utils.db.chunks',
    'tasks': 'utils.db.tasks', 'task_reads': 'utils.information.tasks',
    'meeting_reads': 'utils.information.meetings', 'tools': 'utils.harness.toolbox',
}


def load(name):
    target = MODULES.get(name, name)
    try:
        return importlib.import_module(target)
    except ModuleNotFoundError as error:
        pytest.fail(f'RAG implementation/dependency absent: {error.name}; target {target}', pytrace=False)


def function(module, name):
    value = getattr(module, name, None)
    assert callable(value), f'Missing planned function {module.__name__}.{name}'
    return value


def vector(axis=0, sign=1):
    result = [0.0] * 384
    result[axis] = float(sign)
    return result


def hit(chunk_id=1, *, source='task', parent=101, task=21, score=1.0, **changes):
    row = dict(rrf_score=1.0, source_type=source, parent_id=parent, chunk_id=chunk_id,
               start_index=0, end_index=10, embedding=vector(), score=score, rank=1)
    if source == 'task':
        row.update(task_id=task, task_history_id=parent)
    else:
        row.update(meeting_id=parent, heading='Decisions', subheading=None)
    return row | changes


def identity(row):
    if isinstance(row,(tuple,list)):
        return tuple(row)
    return row['source_type'], row['parent_id'], row['chunk_id']


def resources(**changes):
    return dict(session=None, tokenizer=None, markdown_splitter=None, text_splitter=None,
                index=None, writer=None, writer_lock=asyncio.Lock(),
                inference_lock=asyncio.Lock()) | changes


def context(pool=None, **changes):
    return dict(user_id=7, request_id='request', producer_task=None,
                profile={'user_id': 7, 'name': 'Example User'},
                timezone=ZoneInfo('America/Detroit'), pool=pool or Database(),
                search=resources(transcript_directory='/synthetic/transcripts')) | changes


def tokenizer():
    from tokenizers import Tokenizer, models, pre_tokenizers, processors
    result = Tokenizer(models.WordLevel({'[UNK]': 0, '[CLS]': 1, '[SEP]': 2}, unk_token='[UNK]'))
    result.pre_tokenizer = pre_tokenizers.WhitespaceSplit()
    result.post_processor = processors.TemplateProcessing(
        single='[CLS] $A [SEP]', special_tokens=[('[CLS]', 1), ('[SEP]', 2)])
    return result


class Splitter:
    """Return scripted native splitter results to test source-offset translation."""
    def __init__(self, fragments):
        self.fragments = fragments
        self.calls = []

    def chunk_indices(self, text):
        self.calls.append(text)
        return list(self.fragments)


class Transactions:
    """Audit source-level commit boundaries while leaving persistence to spies."""
    def __init__(self, fail_commit=False):
        self.events = []
        self.fail_commit = fail_commit

    @asynccontextmanager
    async def connection(self):
        connection = SimpleNamespace(execute=AsyncMock())
        self.events.append(('enter', connection))
        try:
            yield connection
        except BaseException:
            self.events.append(('rollback', connection))
            raise
        else:
            if self.fail_commit(connection) if callable(self.fail_commit) else self.fail_commit:
                self.events.append(('rollback', connection))
                raise RuntimeError('synthetic commit failure')
            self.events.append(('commit', connection))
        finally:
            self.events.append(('exit', connection))


def prepared(text='passage', start=0):
    return dict(start_index=start, end_index=start+len(text), text=text, embedding=vector())


def tools():
    selected = function(load('tools'), 'build_tools')()
    return {item.name: item for item in selected}


async def invoke(tool, arguments, identifier='lookup', *, run_context=None):
    from langgraph.graph import END, START, StateGraph, MessagesState
    from langgraph.prebuilt import ToolNode
    from langchain_core.messages import AIMessage

    graph = StateGraph(MessagesState)
    graph.add_node('tools', ToolNode([tool], handle_tool_errors=False))
    graph.add_edge(START, 'tools')
    graph.add_edge('tools', END)
    message = AIMessage(content='', tool_calls=[
        dict(name=tool.name, args=arguments, id=identifier, type='tool_call'),
    ])
    result = await graph.compile().ainvoke({'messages': [message]},
                                           context=context() if run_context is None else run_context)
    return result['messages'][-1]
