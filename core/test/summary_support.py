"""Manual summary contracts: boundary spies and isolated artifacts, never replacement business logic."""
import importlib
import asyncio
import json
from copy import deepcopy
from datetime import UTC, date, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI

from information_support import patch_dependency, person, response
from support import Database, asgi_call

START = datetime(2026, 11, 8, 1, 0, tzinfo=UTC)
TIMEZONE = 'UTC'
MEETING_DATE = date(2026, 11, 8)
SOURCE = '# Meeting summary\nAlice will decide on a vendor tomorrow.\n世界\n'
SUMMARY_KEYS = ('topics', 'decisions', 'people_mentioned', 'not_applied')
TASK_KEYS = {'task_name', 'overview', 'to_dos', 'due_date', 'assignees'}
ROSTER = [person(7) | {'position': 'Executive'}, person(8) | {'position': 'Executive'},
          person(9) | {'position': 'Member'}]


def load(name):
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as error:
        pytest.fail(f'Missing summary implementation/dependency: {error.name}; see core/test/summary.md', pytrace=False)


def function(module, name):
    value = getattr(module, name, None)
    assert callable(value) or hasattr(value, 'ainvoke'), f'Missing planned function {module.__name__}.{name}; see core/test/summary.md'
    return value


def proposed(**changes):
    return dict(task_name='Choose a vendor', overview='Decision requested during the meeting.',
                to_dos=['Compare the stated proposals'], assignees=[8], due_date='2026-11-09') | changes


def submission(meeting_id=31, **changes):
    return dict(meeting_id=meeting_id, topics=['Vendor selection'], decisions=['Keep the current budget'],
                people_mentioned=[8], tasks=[proposed()]) | changes


def skipped(**changes):
    return dict(task_name='Choose a vendor',
                overview='Decision requested during the meeting.', to_dos=['Compare the stated proposals'],
                due_date='2026-11-09', assignees=[person(9)]) | changes


def isolate(monkeypatch, tmp_path, *modules):
    core = tmp_path / 'core'
    transcript = core / 'data/transcript'
    summary = core / 'data/summary'
    temporary = core / 'data/tmp/summary'
    transcript.mkdir(parents=True)
    summary.mkdir(parents=True)
    for module in modules:
        relative = Path(*module.__name__.split('.')).with_suffix('.py')
        monkeypatch.setattr(module, '__file__', str(core / relative))
    monkeypatch.setenv('TRANSCRIPT_DIRECTORY', str(transcript))
    monkeypatch.setenv('SUMMARY_DIRECTORY', str(summary))
    monkeypatch.setenv('TMP_DATA_DIRECTORY', str(temporary.parent))
    return SimpleNamespace(core=core, transcript=transcript, summary=summary, temporary=temporary)


class Endpoint:
    """Execute the real handler with audited SQL/model boundaries and real temporary files."""
    def __init__(self, monkeypatch, tmp_path):
        self.module = load('handlers.meetings')
        handler = function(self.module, 'handle_generate_meeting_summary')
        self.paths = isolate(monkeypatch, tmp_path, self.module)
        (self.paths.transcript / '31.md').write_text(SOURCE, encoding='utf-8')
        self.db = Database()
        self.db.rowcount = 1
        self.calls = []
        self.errors = {}
        self.roster = deepcopy(ROSTER)
        self.current_roster = None
        self.role = 1
        self.can_edit_meeting = True
        self.meeting = dict(meeting_id=31, org_id=11, user_id=7, meeting_title='Frontend title',
                            meeting_zoom_uuid='actual', actual_time=START, scheduled_time=START,
                            meeting_visibility=None, transcript_status='ready', summary_status='pending')
        self.payload = submission()
        self.model_error = None
        self.model_hook = None
        self.write_submission = True
        self.app = FastAPI()
        self.app.state.pool = self.db
        self.app.state.search = {}
        self.app.state.runner = {'model': 'configured-test-model'}
        self.app.state.summary_runner = {'model': 'configured-summary-test-model'}
        self.app.state.chat_guards = {7: 'unrelated-chat'}
        self.app.state.meeting_guards = {}
        self.app.add_api_route('/meetings/summary', handler, methods=['POST'], status_code=204)

        async def parse(request):
            operation = 'meetings/summary'
            request.state.request_id = 'summary-request'
            self.calls.append(('validate_api_request', (operation,), {}))
            return await request.json()
        patch_dependency(monkeypatch, self.module, 'validate_api_request', parse)
        for name in ('load_meeting_row', 'list_organization_members', 'lock_organization',
                     'insert_task', 'set_meeting_summary_status',
                     'set_zoom_transcript_status'):
            patch_dependency(monkeypatch, self.module, name, AsyncMock(side_effect=self.operation(name)), required=False)
        patch_dependency(monkeypatch, self.module, 'run_summary_agent', self.run_model, required=False)
        patch_dependency(monkeypatch, self.module, 'embed_index_task_history', AsyncMock(return_value=None), required=False)

    def operation(self, name):
        async def execute(*args, **kwargs):
            self.calls.append((name, args, kwargs))
            self.db.events.append(name)
            if name in self.errors:
                raise self.errors[name]
            if name == 'load_meeting_row':
                return deepcopy(self.meeting)
            if name == 'list_organization_members':
                if len(args) > 2:
                    return [] if self.role is None else [dict(user_id=7, role_id=self.role,
                                                             can_edit_meeting=self.can_edit_meeting, can_edit_task=False)]
                return deepcopy(self.current_roster if self.current_roster is not None
                                and len(self.named(name)) > 1 else self.roster)
            if name == 'insert_task':
                return dict(task_id=20 + len(self.named(name)), task_history_id=200 + len(self.named(name)))
            return 1
        return execute

    async def run_model(self, *args, **kwargs):
        self.calls.append(('run_summary_agent', args, kwargs))
        self.db.events.append('run_summary_agent')
        assert self.db.events.count('lease_enter') == self.db.events.count('lease_exit'), 'Model retained a DB connection'
        if self.model_hook:
            await self.model_hook()
        if self.write_submission:
            self.paths.temporary.mkdir(parents=True, exist_ok=True)
            (self.paths.temporary / f"{self.payload['meeting_id']}.json").write_text(
                json.dumps(self.payload), encoding='utf-8')
        if self.model_error:
            raise self.model_error

    def named(self, name):
        return [(args, kwargs) for called, args, kwargs in self.calls if called == name]

    async def invoke(self, args=None, user_id=7):
        return response(await asgi_call(self.app, dict(user_id=user_id, args={'meeting_id': 31, 'timezone': TIMEZONE} if args is None else args),
                                        path='/meetings/summary'))

    async def failure(self, args=None):
        try:
            status, body = await self.invoke(args)
        except AssertionError:
            raise
        except Exception as error:
            return getattr(error, 'status_code', 500), error
        assert status >= 400, f'Expected failure, got {status}'
        return status, body

    def statuses(self, name='set_meeting_summary_status'):
        return [args[-1] if args else kwargs['status'] for args, kwargs in self.named(name)]


def scripted_agent(steps, tools):
    """Use native graph/tool execution with only the provider model replaced."""
    from langchain.agents import create_agent
    from langchain_core.language_models.chat_models import BaseChatModel
    from langchain_core.messages import AIMessageChunk, message_chunk_to_message
    from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
    from pydantic import Field

    owner = asyncio.current_task()

    class Model(BaseChatModel):
        steps: list = Field(exclude=True)
        calls: int = 0
        inputs: list = Field(default_factory=list, exclude=True)

        @property
        def _llm_type(self):
            return 'summary-scripted-model'

        def bind_tools(self, tools, **kwargs):
            return self

        def _generate(self, *args, **kwargs):
            raise AssertionError('Expected asynchronous model execution')

        def next_step(self, messages):
            self.inputs.append(list(messages))
            index = self.calls
            self.calls += 1
            value = self.steps[index]
            if isinstance(value, asyncio.CancelledError):
                # LangChain mishandles a provider's self-cancellation; exercise cancellation of the owning request.
                owner.cancel()
            if isinstance(value, BaseException):
                raise value
            return value

        async def _agenerate(self, messages, stop=None, run_manager=None, **kwargs):
            value = self.next_step(messages)
            if isinstance(value, AIMessageChunk):
                value = message_chunk_to_message(value)
            return ChatResult(generations=[ChatGeneration(message=value)])

        async def _astream(self, messages, stop=None, run_manager=None, **kwargs):
            value = self.next_step(messages)
            if not isinstance(value, AIMessageChunk):
                value = AIMessageChunk(content=value.content, tool_calls=value.tool_calls,
                                       invalid_tool_calls=value.invalid_tool_calls)
            yield ChatGenerationChunk(message=value)

    model = Model(steps=steps)
    return create_agent(model=model, tools=tools), model
