"""Changed chat inputs, prompt context, optional-resource lifespan, and tool ownership."""
import asyncio
import inspect
import json
from unittest.mock import AsyncMock, Mock

import pytest

from information_support import patch_dependency
from rag_support import context, function, load
from support import built, native_graph
from test_lifetime import lifetime

pytestmark=pytest.mark.rag


def test_chat_prompt_explains_meeting_to_task_workflow_and_metadata_terms():
    prompt=load('utils.harness.agent').SYSTEM_PROMPT
    for description in [
        'After a meeting finishes',
        'download its Zoom summary to the server',
        'descriptive meeting fields and tasks for organization members to complete',
        'Task history/snapshot ID',
        'Zoom summary processing status',
        'Summary/task extraction processing status',
    ]:
        assert description in prompt


@pytest.mark.parametrize('zone',['UTC','America/Detroit','Asia/Kolkata','Pacific/Kiritimati'])
async def test_chat_parser_accepts_and_preserves_valid_iana_timezone(chat,monkeypatch,zone):
    source=dict(user_id=7,args=dict(prompt='  exact 世界\n',timezone=zone,provider='ignored'))
    monkeypatch.setattr(chat,'validate_api_request',AsyncMock(return_value=source))
    result=await chat.parse_chat_input(None)
    assert result['user_id']==7 and result['args']['prompt']=='  exact 世界\n'
    assert str(result['args']['timezone'])==zone and set(result['args'])=={'prompt','timezone'}


@pytest.mark.parametrize('zone',[None,'',' ','Not/A_Zone',True,7,[],{}])
async def test_chat_parser_rejects_missing_or_invalid_timezone(chat,monkeypatch,zone):
    monkeypatch.setattr(chat,'validate_api_request',AsyncMock(return_value=dict(user_id=7,args=dict(prompt='valid',timezone=zone))))
    with pytest.raises(Exception) as raised:await chat.parse_chat_input(None)
    assert raised.value.status_code==422


async def test_chat_parser_rejects_absent_timezone_key(chat,monkeypatch):
    monkeypatch.setattr(chat,'validate_api_request',AsyncMock(return_value=dict(user_id=7,args=dict(prompt='valid'))))
    with pytest.raises(Exception) as raised:await chat.parse_chat_input(None)
    assert raised.value.status_code==422


def test_agent_constructor_has_only_three_required_positional_or_named_inputs():
    signature=inspect.signature(function(load('utils.harness.agent'),'build_agent'))
    assert list(signature.parameters)==['candidate','system_prompt','tools']
    assert all(p.default is inspect.Parameter.empty and p.kind is inspect.Parameter.POSITIONAL_OR_KEYWORD for p in signature.parameters.values())


async def test_chat_binds_tools_once_and_passes_visible_profile_only_in_prompt(chat,monkeypatch,messages,candidate):
    state=context(request_id='backend-correlation-only');selected=[object()];builder=Mock(return_value=selected);seen=[]
    # These names intentionally identify planned new dependencies in the existing runner.
    monkeypatch.setattr(chat,'build_tools',builder,raising=False)
    graph,_=native_graph([[messages.AIMessageChunk(content='answer')]])
    async def build(chosen,prompt,tools):
        assert chosen is candidate and tools is selected
        assert '7' in prompt and 'Example User' in prompt and 'America/Detroit' in prompt
        assert state['request_id'] not in prompt
        seen.append(prompt)
        return built(graph)
    patch_dependency(monkeypatch,chat,'build_agent',build)
    patch_dependency(monkeypatch,chat,'save_model_response',AsyncMock())
    queue=asyncio.Queue()
    await chat.run_agent([candidate],[messages.HumanMessage(content='My tasks',id='request')],queue,state,state['pool'])
    builder.assert_called_once_with(state)
    assert len(seen)==1 and list(queue._queue)[-1]==('completed',None)


@pytest.mark.parametrize('resource',['embedding','keyword','both'])
async def test_search_resource_startup_failure_keeps_ordinary_backend_available(lifetime,monkeypatch,resource,tmp_path):
    module=lifetime.module
    monkeypatch.setenv('EMBEDDING_MODEL_DIRECTORY',str(tmp_path/'missing-model'))
    monkeypatch.setenv('SEARCH_INDEX_DIRECTORY',str(tmp_path/'keyword'))
    monkeypatch.delattr(module.app.state,'search',raising=False)
    failure=RuntimeError('synthetic unavailable optional resource')
    # Resource initialization itself is outside this unit; the lifespan policy is real.
    if resource in {'embedding','both'}:
        monkeypatch.setattr(module,'load_embedding_model',Mock(side_effect=failure),raising=False)
    if resource in {'keyword','both'}:
        monkeypatch.setattr(module,'open_keyword_index',Mock(side_effect=failure),raising=False)
    async with module.lifespan(module.app):
        assert module.app.state.pool is lifetime.pool
        assert hasattr(module.app.state,'search')
        assert module.app.state.search['inference_lock'] is not None
    assert lifetime.events[-1]=='close'


@pytest.mark.integration
async def test_retrieval_tool_calls_and_results_persist_without_new_sse_events(chat,monkeypatch,messages,candidate):
    from langchain_core.tools import tool
    from support import Database
    @tool
    async def passage()->dict:
        """Return complete synthetic source content."""
        return dict(meeting_id=31,org_id=11,markdown='## Full source\n世界')
    call=messages.AIMessageChunk(content='Looking at the meeting.',tool_calls=[dict(name='passage',args={},id='source',type='tool_call')])
    graph,_=native_graph([[call],[messages.AIMessageChunk(content='Final answer')]], [passage])
    async def build(*args):return built(graph)
    patch_dependency(monkeypatch,chat,'build_agent',build)
    monkeypatch.setattr(chat,'build_tools',lambda state:[passage],raising=False)
    db=Database();state=context(pool=db);queue=asyncio.Queue();saved=[]
    async def save(connection,user_id,rows):saved.extend(rows);return list(range(len(rows)))
    patch_dependency(monkeypatch,chat,'save_messages',save)
    await chat.run_agent([candidate],[messages.HumanMessage(content='Question',id='request')],queue,state,db)
    entries=list(queue._queue)
    assert {item[0] for item in entries}<={'text','completed'} and entries[-1][0]=='completed'
    assert ''.join(value for kind,value in entries if kind=='text')=='Looking at the meeting.Final answer'
    tools=[row for row in saved if row['message_type']=='tool']
    assert len(tools)==1 and '世界' in json.dumps(tools[0]['message_data'],ensure_ascii=False)
    assert all('## Full source' not in value for kind,value in entries if kind=='text')
