"""Real files and native tools, authenticated identity binding, source access, and local metadata."""
import json
from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from information_support import patch_dependency, person, snapshot
from rag_support import context, function, invoke, load, tools
from support import native_graph

pytestmark=pytest.mark.rag


def content(message):
    return json.loads(message.content) if isinstance(message.content,str) else message.content


def test_tool_schemas_expose_filters_but_never_actor_or_timezone():
    selected=tools()
    names={'search_information','get_task_history','get_meeting_summary','get_my_organizations','get_organization_roster'}
    assert names==set(selected)
    for name in names:
        properties=selected[name].tool_call_schema.model_json_schema().get('properties',{})
        assert not {'user_id','pool','search','caller_timezone','timezone','runtime'} & properties.keys()
    assert set(selected['get_my_organizations'].tool_call_schema.model_json_schema().get('properties',{}))==set()
    properties=selected['search_information'].tool_call_schema.model_json_schema()['properties']
    assert {'query','org_id','creation_start_date','creation_end_date','due_start_date','due_end_date','assignee_ids'}<=properties.keys()


async def test_organization_discovery_returns_only_bound_users_ids_and_names(monkeypatch):
    module=load('toolbox.organizations');spy=AsyncMock(return_value=[dict(org_id=11,org_name='One',position='Leader')])
    patch_dependency(monkeypatch,module,'list_user_organizations',spy)
    state=context();result=await invoke(tools()['get_my_organizations'],{}, run_context=state)
    assert content(result)==[{'Organization ID':11,'Organization name':'One'}]
    assert spy.await_args.args[1]==7


@pytest.mark.parametrize('allowed',[True,False])
async def test_roster_checks_membership_before_reading_and_returns_native_error(monkeypatch,allowed):
    module=load('toolbox.organizations');events=[]
    async def membership(connection,org_id,user_id):
        events.append(('access',org_id,user_id))
        if not allowed:raise HTTPException(422,'private diagnostic that must not reach model')
        return 1
    async def roster(connection,org_id):events.append(('roster',org_id));return [person(8)|dict(role_id=2,role_name='guest')]
    patch_dependency(monkeypatch,module,'validate_member',membership)
    patch_dependency(monkeypatch,module,'list_organization_members',roster)
    result=await invoke(tools()['get_organization_roster'],{'org_id':11})
    assert events[0]==('access',11,7)
    if allowed:
        assert result.status=='success' and events[1]==('roster',11)
        assert content(result)['Organization ID']==11
    else:
        assert result.status=='error' and result.tool_call_id=='lookup'
        assert events==[('access',11,7)] and 'private diagnostic' not in result.content


@pytest.mark.parametrize('role_id,role_name',[(1,'chair'),(7,'reviewer'),(2,'guest')])
async def test_roster_returns_member_identity_and_role_without_changing_query_rows(monkeypatch,role_id,role_name):
    from copy import deepcopy
    module=load('toolbox.organizations');rows=[person(8)|dict(role_id=role_id,role_name=role_name)];before=deepcopy(rows)
    patch_dependency(monkeypatch,module,'validate_member',AsyncMock(return_value=1))
    patch_dependency(monkeypatch,module,'list_organization_members',AsyncMock(return_value=rows))
    result=content(await invoke(tools()['get_organization_roster'],{'org_id':11}))
    assert result=={'Organization ID':11,'Members':[{'User ID':8,'Username':'user8',
                   'First name':'first','Last name':'last8','Role ID':role_id,'Role name':role_name}]}
    assert rows==before


@pytest.mark.parametrize('name,dependency,args',[
    ('get_task_history','read_task_history',{'task_id':21}),
    ('get_meeting_summary','validate_read_meeting',{'meeting_id':31}),
    ('get_organization_roster','validate_member',{'org_id':11}),
])
async def test_denied_lookup_is_native_tool_failure_not_raised_http(monkeypatch,name,dependency,args):
    module=load(tools()[name].coroutine.__module__)
    patch_dependency(monkeypatch,module,dependency,AsyncMock(side_effect=HTTPException(422,'unsafe detail')))
    result=await invoke(tools()[name],args,'denied')
    assert result.status=='error' and result.tool_call_id=='denied'
    assert 'unsafe detail' not in result.content and result.content.strip()


async def test_full_meeting_tool_returns_only_ids_and_markdown(monkeypatch):
    module=load('toolbox.meetings');access=AsyncMock(return_value=(dict(meeting_id=31,org_id=11,transcript_status='ready'),2))
    read=AsyncMock(return_value='## Decisions\nFull 世界 summary')
    patch_dependency(monkeypatch,module,'validate_read_meeting',access)
    patch_dependency(monkeypatch,module,'load_meeting_markdown',read)
    result=await invoke(tools()['get_meeting_summary'],{'meeting_id':31})
    assert content(result)=={'Meeting ID':31,'Organization ID':11,'Zoom summary Markdown':'## Decisions\nFull 世界 summary'}
    assert access.await_args.args[1:]==(7,31) and read.await_count==1


async def test_full_meeting_not_ready_never_reads_file(monkeypatch):
    module=load('toolbox.meetings');read=AsyncMock()
    patch_dependency(monkeypatch,module,'validate_read_meeting',AsyncMock(return_value=(dict(meeting_id=31,org_id=11,transcript_status='pending'),2)))
    patch_dependency(monkeypatch,module,'load_meeting_markdown',read)
    result=await invoke(tools()['get_meeting_summary'],{'meeting_id':31})
    assert result.status=='error';read.assert_not_called()


@pytest.mark.parametrize('error',[FileNotFoundError('unsafe path'),UnicodeError('unsafe content'),ValueError('short source')])
async def test_full_meeting_source_failure_is_controlled(monkeypatch,error):
    module=load('toolbox.meetings')
    patch_dependency(monkeypatch,module,'validate_read_meeting',AsyncMock(return_value=(dict(meeting_id=31,org_id=11,transcript_status='ready'),2)))
    patch_dependency(monkeypatch,module,'load_meeting_markdown',AsyncMock(side_effect=error))
    result=await invoke(tools()['get_meeting_summary'],{'meeting_id':31},'missing-source')
    assert result.status=='error' and result.tool_call_id=='missing-source'
    assert str(error) not in result.content


async def test_search_tool_forwards_filters_with_bound_identity_and_timezone(monkeypatch):
    module=load('toolbox.search');search=AsyncMock(return_value=[])
    patch_dependency(monkeypatch,module,'search_chunks',search)
    state=context()
    args=dict(query='my work',org_id=11,creation_start_date='2026-01-01',creation_end_date='2026-02-01',
              due_start_date='2026-03-01',due_end_date='2026-04-01',assignee_ids=[7,8])
    result=await invoke(tools()['search_information'],args, run_context=state)
    assert content(result)==[] and result.status=='success'
    assert result.content=='[]'
    call=search.await_args
    assert call.args[:4]==(state['pool'],state['search'],7,'my work')
    assert call.kwargs['caller_timezone']==state['timezone']
    for name,value in args.items():
        if name!='query':assert call.kwargs[name]==value


async def test_organization_discovery_expected_error_is_native_failure(monkeypatch):
    module=load('toolbox.organizations')
    patch_dependency(monkeypatch,module,'list_user_organizations',AsyncMock(side_effect=HTTPException(422,'unsafe detail')))
    result=await invoke(tools()['get_my_organizations'],{},'organizations')
    assert result.status=='error' and result.tool_call_id=='organizations' and 'unsafe detail' not in result.content


async def test_unexpected_nonsearch_tool_error_is_left_to_chat_error_path(monkeypatch):
    module=load('toolbox.tasks');error=RuntimeError('synthetic unexpected execution failure')
    patch_dependency(monkeypatch,module,'read_task_history',AsyncMock(side_effect=error))
    with pytest.raises(RuntimeError) as caught:
        await invoke(tools()['get_task_history'],{'task_id':21})
    assert caught.value is error


async def test_task_history_metadata_uses_caller_timezone_without_changing_due_date(monkeypatch):
    module=load('toolbox.tasks');timestamp=datetime(2026,1,1,2,tzinfo=UTC)
    row={key:value for key,value in snapshot(task_history_ts=timestamp,snapshot_status='current',
        editor=person(7),assignees=[person(7),person(8)]).items() if key not in ('task_id','org_id','meeting_id')}
    patch_dependency(monkeypatch,module,'read_task_history',AsyncMock(return_value=dict(
        task_id=21,task_name='Task',org_id=11,org_name='One',history=[row])))
    result=content(await invoke(tools()['get_task_history'],{'task_id':21}))
    stamp=datetime.fromisoformat(result['Task history'][0]['Snapshot recorded at'])
    assert stamp.date().isoformat()=='2025-12-31' and stamp.utcoffset().total_seconds()==-18000
    assert result['Task history'][0]['Task due date']=='2026-11-20'


@pytest.mark.integration
async def test_native_graph_continues_after_denied_tool_and_preserves_failed_message(monkeypatch,messages):
    module=load('toolbox.organizations')
    patch_dependency(monkeypatch,module,'validate_member',AsyncMock(side_effect=HTTPException(422,'unavailable')))
    selected=tools()['get_organization_roster']
    call=messages.AIMessageChunk(content='',tool_calls=[dict(name=selected.name,args={'org_id':99},id='call',type='tool_call')])
    graph,model=native_graph([[call],[messages.AIMessageChunk(content='I could not access that roster.')]], [selected])
    from test_native_agent import final
    _,history=await final(graph,[messages.HumanMessage(content='Find the roster')], context=context())
    failed=[item for item in history if isinstance(item,messages.ToolMessage)]
    assert len(failed)==1 and failed[0].status=='error' and failed[0].tool_call_id=='call'
    assert history[-1].text=='I could not access that roster.' and model.calls==2


@pytest.mark.parametrize('newline',['\n','\r\n'])
@pytest.mark.parametrize('fragment',[False,True])
async def test_markdown_loader_reads_exact_bytes_without_newline_normalization(tmp_path,newline,fragment):
    source=('## Café'+newline+'世界 👩🏽‍💻'+newline).encode()
    (tmp_path/'31.md').write_bytes(source)
    function_=function(load('meeting_reads'),'load_meeting_markdown')
    if fragment:
        start=len(('## Café'+newline).encode());result=await function_(31,tmp_path,start,len(source))
        assert result==source[start:].decode()
    else:assert await function_(31,tmp_path)==source.decode()


@pytest.mark.parametrize('case',['missing','short','invalid-utf8','half-bound'])
async def test_markdown_loader_rejects_unrecoverable_ranges(tmp_path,case):
    path=tmp_path/'31.md';path.write_bytes(b'body')
    args=(31,tmp_path)
    if case=='missing':path.unlink()
    if case=='short':args+=(0,100)
    if case=='invalid-utf8':path.write_bytes(b'\xff')
    if case=='half-bound':args+=(1,None)
    with pytest.raises((OSError,ValueError,UnicodeError)):
        await function(load('meeting_reads'),'load_meeting_markdown')(*args)


@pytest.mark.parametrize('role,expected',[(2,[31]),(7,[31,32]),(1,[31,32])])
async def test_reusable_history_reader_reuses_query_and_filters_linked_meetings(monkeypatch,role,expected):
    module=load('task_reads')
    current=snapshot(task_history_id=103,task_visibility=None)
    rows=[current|dict(meeting_id=31,source_meeting_id=31,editor=None,meeting_visibility=None,meeting_title='Public'),
          snapshot(task_history_id=102,meeting_id=32,source_meeting_id=32,editor=None,task_visibility=[7],meeting_visibility=[7],meeting_title='Private'),
          snapshot(task_history_id=101,meeting_id=None,source_meeting_id=None,task_visibility=[7,8],meeting_visibility=None,meeting_title=None)]
    patch_dependency(monkeypatch,module,'validate_read_task',AsyncMock(return_value=(current,dict(role_id=role))))
    query=AsyncMock(return_value=rows);patch_dependency(monkeypatch,module,'load_one_task_full_history',query)
    patch_dependency(monkeypatch,module,'load_users',AsyncMock(return_value=[person(7),person(8)]))
    patch_dependency(monkeypatch,module,'get_organization',AsyncMock(return_value=dict(org_id=11,org_name='One')))
    patch_dependency(monkeypatch,module,'list_organization_roles',AsyncMock(return_value=[dict(role_id=7)]))
    result=await function(module,'read_task_history')(object(),7,21)
    assert result['org_id']==11 and result['org_name']=='One'
    assert [row['meeting_id'] for row in result['history'] if 'meeting_id' in row]==expected
    assert [row['snapshot_status'] for row in result['history']]==['current','historical','historical']
    assert [row['task_visibility'] for row in result['history']]==[None,[7],[7]]
    assert query.await_count==1 and query.await_args.args[1]==21


@pytest.mark.parametrize('source',['manual','visible-meeting','hidden-meeting'])
async def test_full_history_uses_readable_labels_and_preserves_people_and_source_visibility(monkeypatch,source):
    from copy import deepcopy
    module=load('toolbox.tasks')
    deleted=dict(user_id=99,user_name=None,first_name=None,last_name=None)
    row=dict(task_history_id=105,task_history_ts=datetime(2026,1,1,2,tzinfo=UTC),
             task_name='Historical task name',task_visibility='executives',status='complete',
             overview='First line\n世界 second line',due_date=None,to_dos=['one','two'],
             snapshot_status='historical',editor=person(7) if source=='manual' else None,
             assignees=[person(8),deleted])
    if source=='visible-meeting':row.update(meeting_id=31,meeting_title='Visible meeting')
    data=dict(task_id=21,task_name='Current task name',org_id=11,org_name='One',history=[row])
    before=deepcopy(data)
    query=AsyncMock(return_value=data);patch_dependency(monkeypatch,module,'read_task_history',query)
    result=content(await invoke(tools()['get_task_history'],{'task_id':21}))
    assert set(result)=={'Task ID','Task name','Organization ID','Organization name','Task history'}
    assert result['Task ID']==21 and result['Task name']=='Current task name'
    assert result['Organization ID']==11 and result['Organization name']=='One'
    item=result['Task history'][0]
    expected={'Task history/snapshot ID':105,'Snapshot recorded at':'2025-12-31T21:00:00-05:00',
              'Task name':'Historical task name','Task visibility':'executives','Task completion status':'complete',
              'Overview':row['overview'],'Task due date':None,'To-dos':['one','two'],'Snapshot status':'historical',
              'Produced by':'manual edition' if source=='manual' else 'meeting',
              'Editor user ID':7 if source=='manual' else None,
              'Editor':{'User ID':7,'Username':'user7','First name':'first','Last name':'last7'} if source=='manual' else None,
              'Assignee user IDs':[8,99],
              'Assignees':[{'User ID':8,'Username':'user8','First name':'first','Last name':'last8'},
                           {'User ID':99,'Username':None,'First name':None,'Last name':None}]}
    if source=='visible-meeting':expected.update({'Source meeting ID':31,'Source meeting title':'Visible meeting'})
    elif source=='manual':expected['Source meeting ID']=None
    assert item==expected
    assert query.await_args.args[1:]==(7,21) and data==before


async def test_full_history_empty_result_preserves_readable_top_level_fields(monkeypatch):
    module=load('toolbox.tasks')
    patch_dependency(monkeypatch,module,'read_task_history',AsyncMock(return_value=dict(
        task_id=21,task_name='Task',org_id=11,org_name='One',history=[])))
    result=content(await invoke(tools()['get_task_history'],{'task_id':21}))
    assert result=={'Task ID':21,'Task name':'Task','Organization ID':11,'Organization name':'One','Task history':[]}


async def test_cached_tool_keeps_concurrent_caller_context_separate(monkeypatch):
    import asyncio

    async def organizations(connection, user_id):
        return [dict(org_id=user_id, org_name=f'Organization {user_id}')]

    monkeypatch.setattr(load('toolbox.organizations'), 'list_user_organizations', organizations)
    tool = tools()['get_my_organizations']
    alice, bob = await asyncio.gather(
        invoke(tool, {}, run_context=context(user_id=12)),
        invoke(tool, {}, run_context=context(user_id=23)),
    )
    assert content(alice) == [{'Organization ID': 12, 'Organization name': 'Organization 12'}]
    assert content(bob) == [{'Organization ID': 23, 'Organization name': 'Organization 23'}]
