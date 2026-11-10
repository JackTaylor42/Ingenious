import asyncio
import importlib
import json
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock, Mock


def bind(monkeypatch, module, name, value):
    """Patch a documented dependency regardless of direct or module import style."""
    found = False
    if hasattr(module, name):
        monkeypatch.setattr(module, name, value)
        found = True
    for imported in list(vars(module).values()):
        if isinstance(imported, ModuleType) and hasattr(imported, name):
            monkeypatch.setattr(imported, name, value)
            found = True
    assert found, f'Adapt test binding for {module.__name__}.{name}; do not weaken the contract'


def state(user_id=7, request_id=41):
    return dict(user_id=user_id, request_id=request_id,
                human_message_id=str(request_id), producer_task=None)


def built(agent, clients=()):
    return agent, list(clients)


def unpack_built(result):
    agent, clients = result
    return agent, clients


def error_notice(status=None):
    return dict(message='Provider request failed', status_code=status, error_type='RuntimeError')


def events_from_wire(frames):
    data = b''.join(x.get('body', b'') for x in frames if x['type']=='http.response.body')
    events = []
    for block in data.decode().replace('\r\n', '\n').split('\n\n'):
        fields = [line for line in block.splitlines() if line and not line.startswith(':')]
        payload = [line[6:] if line.startswith('data: ') else line[5:] for line in fields if line.startswith('data:')]
        if payload:
            name = next((line.split(':',1)[1].strip() for line in fields if line.startswith('event:')), 'message')
            events.append((name, '\n'.join(payload)))
    return events


async def asgi_call(app, body, *, path='/chat', method='POST', query=b'', disconnect=None, send_hook=None, headers=None, timeout=3):
    frames = []
    first = True
    disconnected = disconnect or asyncio.Event()
    raw = body if isinstance(body, bytes) else json.dumps(body).encode()
    scope = dict(type='http', asgi={'version':'3.0','spec_version':'2.4'},
                 http_version='1.1', method=method, scheme='http', path=path,
                 raw_path=path.encode(), query_string=query, root_path='',
                 headers=[(b'content-type',b'application/json'),
                          *((name.lower().encode(),value.encode()) for name,value in (headers or {}).items())],
                 client=('127.0.0.1',1), server=('test',80))
    async def receive():
        nonlocal first
        if first:
            first = False
            return dict(type='http.request', body=raw, more_body=False)
        await disconnected.wait()
        return {'type':'http.disconnect'}
    async def send(frame):
        frames.append(dict(frame))
        if send_hook:
            await send_hook(frame)
    async with asyncio.timeout(timeout):
        await app(scope, receive, send)
    return frames


class Database:
    """Boundary double; SQL meaning is checked separately against PostgreSQL."""
    def __init__(self, fail=None, error=None):
        self.events = []
        self.fail = fail
        self.error = error or RuntimeError('database boundary failed')
        self.rows = []
        self.row = {'exists': True, 'request_id':41, 'message_id':101}
        self.calls = []
        self.committed = False
        self.released = False
        self.inserts = 0

    def boundary(self, name):
        self.events.append(name)
        if self.fail == name:
            raise self.error

    def connection(self):
        return Lease(self, 'lease')

    def transaction(self):
        return Lease(self, 'transaction')

    async def execute(self, query, params=None):
        self.calls.append((str(query), params))
        self.boundary('execute')
        self.inserts += 1
        if self.fail == 'second_insert' and self.inserts == 2:
            raise self.error
        return self

    async def fetchone(self):
        self.boundary('fetch')
        return self.row

    async def fetchall(self):
        self.boundary('fetch')
        return self.rows

    def __aiter__(self):
        async def rows():
            self.boundary('fetch')
            for row in self.rows:
                yield row
        return rows()


class Lease:
    def __init__(self, db, kind):
        self.db, self.kind = db, kind

    async def __aenter__(self):
        self.db.boundary(self.kind + '_enter')
        return self.db

    async def __aexit__(self, kind, error, traceback):
        # Pool connection contexts commit or roll back just like native psycopg.
        try:
            if error is not None:
                self.db.events.append('rollback')
            else:
                self.db.boundary('commit')
                self.db.committed = True
        finally:
            # Commit failure still returns ownership to the pool's cleanup path.
            if self.kind == 'lease':
                self.db.released = True
        self.db.boundary(self.kind + '_exit')


def native_graph(steps, tools=()):
    """Use real LangChain streaming/state/tool execution, replacing only the model."""
    from langchain.agents import create_agent
    from langchain_core.language_models.chat_models import BaseChatModel
    from langchain_core.outputs import ChatGenerationChunk
    from pydantic import Field

    class ScriptedModel(BaseChatModel):
        steps: list = Field(exclude=True)
        calls: int = 0
        inputs: list = Field(default_factory=list, exclude=True)

        @property
        def _llm_type(self):
            return 'test-scripted-model'

        def bind_tools(self, tools, **kwargs):
            return self

        def _generate(self, *args, **kwargs):
            raise AssertionError('Expected native async streaming')

        async def _astream(self, messages, stop=None, run_manager=None, **kwargs):
            self.inputs.append(list(messages))
            index = self.calls
            self.calls += 1
            for item in self.steps[index]:
                if isinstance(item, BaseException):
                    raise item
                if isinstance(item, asyncio.Event):
                    await item.wait()
                else:
                    yield ChatGenerationChunk(message=item)

    model = ScriptedModel(steps=steps)
    return create_agent(model=model, tools=list(tools)), model


def assert_controlled(value, canary):
    text = str(value)
    assert canary not in text
    assert 'Traceback (most recent call last)' not in text
    if isinstance(value, dict):
        assert not any(isinstance(x, BaseException) for x in value.values())
