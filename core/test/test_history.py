import copy
import json
from datetime import UTC, datetime
from unittest.mock import Mock

import pytest

from support import bind


@pytest.mark.parametrize('content',[None,'',' \n\t',[],{}])
def test_empty_tool_error_explanation(modules,content):
    assert modules('agent').tool_error_description(content) is None


@pytest.mark.parametrize('content',['  actual failure \n',[{'type':'text','text':'failed'}],{'reason':'bad arguments'}])
def test_actual_tool_error_explanation(modules,content):
    before=copy.deepcopy(content)
    result=modules('agent').tool_error_description(content)
    assert (result==content if isinstance(content,str) else json.loads(result)==content)
    assert content==before


def test_unserializable_tool_explanation_raises(modules):
    with pytest.raises(TypeError):modules('agent').tool_error_description({'bad':object()})


@pytest.mark.parametrize('kind,status',[('human',None),('ai',None),('tool','success'),('tool','error')])
@pytest.mark.parametrize('content',['text','', [{'type':'text','text':'structured'}]])
def test_db_message_complete_payload(modules,messages,kind,status,content):
    msg=({'human':messages.HumanMessage,'ai':messages.AIMessage,'tool':messages.ToolMessage}[kind])(
        content=content,id='original',**({'tool_call_id':'call','status':status} if status else {}))
    before=messages.message_to_dict(msg)
    ts=datetime.now(UTC)
    row=modules('agent').db_message(msg,ts)
    assert set(row)=={'message_type','message_data','message_ts','error','err_msg'}
    assert row['message_type']==kind and row['message_data']==before and row['message_ts']==ts
    assert row['error'] is (status=='error')
    if status!='error':assert row['err_msg'] is None
    elif content:assert (row['err_msg']==content if isinstance(content,str) else json.loads(row['err_msg'])==content)
    else:assert row['err_msg'] is None
    assert messages.message_to_dict(msg)==before


def test_db_message_does_not_describe_success(modules,messages,monkeypatch):
    module=modules('agent')
    explanation=Mock(side_effect=AssertionError('Only tool errors have an explanation'))
    bind(monkeypatch,module,'tool_error_description',explanation)
    module.db_message(messages.AIMessage(content='ok'),datetime.now(UTC))
    explanation.assert_not_called()


def test_db_message_rejects_unserializable_metadata(modules,messages):
    msg=messages.AIMessage(content='text',additional_kwargs={'unsupported':object()})
    with pytest.raises((TypeError,ValueError)):modules('agent').db_message(msg,datetime.now(UTC))


@pytest.mark.integration
def test_conversion_history_roundtrip(modules,messages):
    original=[messages.HumanMessage(content='prompt',id='41'),
        messages.AIMessage(content=[{'type':'reasoning','reasoning':'thought'}, {'type':'text','text':'answer'}],
                           id='assistant',response_metadata={'opaque':'preserved'},
                           tool_calls=[{'name':'getWeather','args':{'lat':0,'lon':0},'id':'call','type':'tool_call'}]),
        messages.ToolMessage(content='failure',tool_call_id='call',status='error')]
    rows=[modules('agent').db_message(m,datetime.now(UTC)) for m in original]
    restored=modules('agent').restore_history(rows)
    assert [messages.message_to_dict(m) for m in restored]==[messages.message_to_dict(m) for m in original]
    assert modules('agent').restore_history([])==[]


@pytest.mark.parametrize('row',[{}, {'message_data':{}},{'message_data':{'type':'unknown','data':{}}}])
def test_restore_rejects_malformed_storage(modules,row):
    with pytest.raises(Exception):modules('agent').restore_history([row])


@pytest.mark.parametrize('case',['unanswered','answered','no_id','earlier','parsed','no_ai','empty','duplicate_id'])
def test_terminal_invalid_repair(modules,messages,case):
    invalid={'name':'getWeather','args':'{','id':None if case=='no_id' else 'broken','error':'malformed','type':'invalid_tool_call'}
    ai=messages.AIMessage(content='',invalid_tool_calls=[invalid,invalid] if case=='duplicate_id' else [invalid])
    original=[messages.HumanMessage(content='prompt',id='41'),ai]
    if case=='answered':original.append(messages.ToolMessage(content='existing',tool_call_id='broken',status='error'))
    if case=='earlier':original.append(messages.AIMessage(content='later'))
    if case=='parsed':original[-1]=messages.AIMessage(content='',tool_calls=[{'name':'getWeather','args':{},'id':'parsed','type':'tool_call'}])
    if case=='no_ai':original=original[:1]
    if case=='empty':original=[]
    before=[messages.message_to_dict(x) for x in original]
    result=modules('agent').repair_terminal_invalid_calls(original)
    assert [messages.message_to_dict(x) for x in original]==before
    expected=1 if case in {'unanswered','duplicate_id'} else 0
    assert len(result)==len(original)+expected
    if expected:
        assert result[-1].tool_call_id=='broken' and result[-1].status=='error' and result[-1].content
    again=modules('agent').repair_terminal_invalid_calls(result)
    assert [messages.message_to_dict(x) for x in again]==[messages.message_to_dict(x) for x in result]


def test_select_only_generated_suffix(modules,messages):
    old=messages.AIMessage(content='old')
    human=messages.HumanMessage(content='new',id='41')
    generated=[messages.AIMessage(content='new'),messages.ToolMessage(content='tool',tool_call_id='call')]
    assert modules('agent').select_current_messages([old,human,*generated],'41')==generated
    assert modules('agent').select_current_messages([old,human],'41')==[]


@pytest.mark.parametrize('count',[0,2])
def test_select_requires_unique_boundary(modules,messages,count):
    values=[messages.HumanMessage(content='prompt',id='41') for _ in range(count)]
    with pytest.raises(Exception):modules('agent').select_current_messages(values,'41')


def test_build_tools_schema_has_no_resources(modules,monkeypatch):
    import httpx
    monkeypatch.setattr(httpx,'AsyncClient',Mock(side_effect=AssertionError('No HTTP during tool assembly')))
    tools=modules('agent').build_tools()
    tools=list(tools.values()) if isinstance(tools,dict) else tools
    weather=next(t for t in tools if t.name=='getWeather')
    assert weather.description
    assert set(weather.args_schema.model_json_schema()['properties'])=={'lat','lon'}
