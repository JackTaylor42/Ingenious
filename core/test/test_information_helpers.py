import asyncio
import json
from copy import deepcopy
from datetime import date
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from information_support import FIELDS, SUMMARY_KEYS, changing, load, meeting, patch_dependency, person, snapshot
from summary_support import skipped


@pytest.mark.information(4)
@pytest.mark.parametrize('kind',['task','meeting'])
@pytest.mark.parametrize('found',[False,True])
async def test_require_element(kind,found,monkeypatch):
    module=load('utils.information.tasks' if kind=='task' else 'utils.information.meetings');connection=object()
    row=snapshot(task_visibility='executives') if kind=='task' else meeting(meeting_visibility='executives')
    query=AsyncMock(return_value=row if found else None)
    patch_dependency(monkeypatch,module,'load_task' if kind=='task' else 'load_meeting',query)
    if found:assert await getattr(module,'require_'+kind)(connection,11,21 if kind=='task' else 31)==row
    else:
        with pytest.raises(HTTPException) as caught:await getattr(module,'require_'+kind)(connection,11,21 if kind=='task' else 31)
        assert caught.value.status_code==422 and caught.value.detail=='Requested item is unavailable.'
    assert query.await_count==1 and query.call_args.args[0] is connection
    assert 11 in query.call_args.args
    values=list(query.call_args.args[2:])+list(query.call_args.kwargs.values())
    assert (21 if kind=='task' else 31) in values


@pytest.mark.information(4)
@pytest.mark.parametrize('kind',['task','meeting'])
@pytest.mark.parametrize('cancel',[False,True])
async def test_require_query_failure(kind,cancel,monkeypatch):
    module=load('utils.information.tasks' if kind=='task' else 'utils.information.meetings');error=asyncio.CancelledError() if cancel else RuntimeError('read')
    patch_dependency(monkeypatch,module,'load_task' if kind=='task' else 'load_meeting',AsyncMock(side_effect=error))
    with pytest.raises(type(error)) as raised:await getattr(module,'require_'+kind)(object(),11,21)
    assert raised.value is error


@pytest.mark.information(5)
@pytest.mark.parametrize('visibility,positions,ids,expected,error',[
 ('all',{},[],[],None),('all',{2:'Member',3:'Executive',4:'Leader'},[4,2,4,3],[4,2,3],None),
 ('executives',{3:'Executive',4:'Leader'},[4,3,4],[4,3],None),
 ('all',{},[9],None,'Assignee is not a member of this organization.'),
 ('executives',{2:'Member'},[2],None,None),
 ('executives',{2:'Member'},[2,9],None,None),
 ('executives',{2:'Member'},[9,2],None,'Assignee is not a member of this organization.'),
])
async def test_validate_assignees(visibility,positions,ids,expected,error,monkeypatch):
    module=load('utils.information.tasks');connection=object();before=ids.copy()
    query=AsyncMock(return_value=[dict(user_id=i,position=p) for i,p in positions.items()])
    patch_dependency(monkeypatch,module,'list_organization_members',query)
    if expected is None:
        with pytest.raises(HTTPException) as caught:await module.validate_assignees(connection,11,ids,visibility)
        assert caught.value.status_code==422 and isinstance(caught.value.detail,str)
        if error:assert caught.value.detail==error
        elif visibility=='executives' and ids[0] in positions:
            assert caught.value.detail!='Assignee is not a member of this organization.'
    else:assert await module.validate_assignees(connection,11,ids,visibility)==expected
    assert ids==before and query.await_count<=1
    if query.await_count:
        assert query.call_args.args[0] is connection
        submitted=query.call_args.args[2] if len(query.call_args.args)>2 else query.call_args.kwargs['user_ids']
        assert submitted==list(dict.fromkeys(ids))


@pytest.mark.information(5)
@pytest.mark.parametrize('old,new,ids,expected,queries',[
 ('all','all',[2],None,0),('executives','executives',[],None,0),
 ('executives','all',[2,9],[],0),('all','executives',[9,4,2,3,2],[2],1),
 ('all','executives',[4,3],[],1),('all','executives',[],[],None),
])
async def test_visibility_effects(old,new,ids,expected,queries,monkeypatch):
    module=load('utils.information.tasks');before=ids.copy();connection=object()
    query=AsyncMock(return_value=[{'user_id':2,'position':'Member'},{'user_id':3,'position':'Executive'},{'user_id':4,'position':'Leader'}])
    patch_dependency(monkeypatch,module,'list_organization_members',query)
    if expected is None:
        with pytest.raises(HTTPException) as caught:await module.visibility_effects(connection,11,ids,old,new)
        assert caught.value.status_code==409 and caught.value.detail=='Task visibility is unchanged.'
    else:assert await module.visibility_effects(connection,11,ids,old,new)==expected
    assert ids==before
    if queries is not None:assert query.await_count==queries
    if query.await_count:
        assert query.call_args.args[0] is connection
        supplied=query.call_args.args[2] if len(query.call_args.args)>2 else query.call_args.kwargs['user_ids']
        assert set(supplied)==set(ids) and len(supplied)==len(set(ids))


@pytest.mark.information(5)
@pytest.mark.parametrize('field,value',[('overview',''),('to_dos',[]),('to_dos',['two','one']),
 ('due_date',None),('due_date',date(2027,1,1)),('status','complete'),('status','incomplete')])
@pytest.mark.parametrize('unchanged',[False,True])
async def test_change_task_field(field,value,unchanged,monkeypatch):
    module=load('utils.information.tasks');row=snapshot(status='complete' if value!='complete' else 'incomplete')
    if unchanged:row[field]=deepcopy(value)
    before=deepcopy(row);query=AsyncMock(return_value=row)
    patch_dependency(monkeypatch,module,'require_task',query)
    if unchanged:
        with pytest.raises(HTTPException) as caught:await module.change_task_field(object(),11,21,field,value)
        assert caught.value.status_code==409
    else:
        result=await module.change_task_field(object(),11,21,field,value)
        assert result is row and result==before|{field:value}
    assert row==(before if unchanged else before|{field:value}) and query.await_count==1


@pytest.mark.information(5)
@pytest.mark.parametrize('visibility',['all','executives'])
@pytest.mark.parametrize('empty',[False,True])
async def test_remove_user_assignments(visibility,empty,monkeypatch):
    module=load('utils.information.tasks');connection=object()
    rows=[] if empty else [snapshot(task_id=21,status='complete'),snapshot(task_id=22,task_visibility='executives',assignees=[8])]
    before=deepcopy(rows);query=AsyncMock(return_value=rows)
    patch_dependency(monkeypatch,module,'load_organization_tasks',query)
    patch_dependency(monkeypatch,module,'require_task',AsyncMock(side_effect=lambda connection,org_id,task_id:deepcopy(next(row for row in rows if row['task_id']==task_id))))
    result=await module.remove_user_assignments(connection,11,8,visibility)
    assert result==[{'task_id':r['task_id'],'snapshot':r|{'assignees':[i for i in r['assignees'] if i!=8]}} for r in rows]
    assert rows==before and query.await_count==1
    assert query.call_args.args[:2]==(connection,11)
    assert query.call_args.kwargs.get('assignee_id')==8
    assert query.call_args.kwargs.get('task_visibility')==('executives' if visibility=='executives' else None)


@pytest.mark.information(5)
@pytest.mark.parametrize('function,dependency,args',[
 ('validate_assignees','list_organization_members',(11,[8],'all')),
 ('visibility_effects','list_organization_members',(11,[8],'all','executives')),
 ('change_task_field','require_task',(11,21,'overview','new')),
 ('remove_user_assignments','load_organization_tasks',(11,8,'all'))])
@pytest.mark.parametrize('error',[HTTPException(422,'unavailable'),RuntimeError('failure'),asyncio.CancelledError()])
async def test_task_helper_failure_stops_composition(function,dependency,args,error,monkeypatch):
    module=load('utils.information.tasks');query=AsyncMock(side_effect=error)
    patch_dependency(monkeypatch,module,dependency,query)
    with pytest.raises(type(error)) as caught:await getattr(module,function)(object(),*args)
    assert caught.value is error and query.await_count==1


@pytest.mark.information(6)
@pytest.mark.parametrize('failure',[None,'prepare','delete'])
async def test_remove_membership_composition(failure,monkeypatch):
    module=load('utils.information.members');connection=object();calls=[];changes=[{'task_id':21,'snapshot':changing(snapshot())}]
    async def prepare(*args,**kwargs):
        calls.append(('prepare',args,kwargs))
        if failure=='prepare':raise RuntimeError('prepare')
        return changes
    async def delete(*args):
        calls.append(('delete',args,{}))
        if failure=='delete':raise RuntimeError('delete')
        return 1
    patch_dependency(monkeypatch,module,'remove_user_assignments',prepare)
    patch_dependency(monkeypatch,module,'delete_membership',delete)
    if failure:
        with pytest.raises(RuntimeError):await module.remove_membership(connection,11,8)
    else:assert await module.remove_membership(connection,11,8)==changes
    assert [call[0] for call in calls]==(['prepare'] if failure=='prepare' else ['prepare','delete'])
    assert calls[0][1][:3]==(connection,11,8)
    assert (calls[0][1][3:] or (calls[0][2].get('visibility'),))==('all',)


@pytest.mark.information(7)
@pytest.mark.zoom(17)
@pytest.mark.parametrize('payload', [
 {}, {'topics': [], 'decisions': [], 'people_mentioned': [], 'not_applied': []},
 {'topics': ['b', 'a'], 'decisions': ['x'], 'people_mentioned': [person(8)],
  'not_applied': [skipped(task_name='b'), skipped(task_name='a')]},
])
async def test_summary_valid_fields_and_missing_fields(payload, tmp_path, monkeypatch):
    module=load('utils.information.meetings');monkeypatch.setenv('SUMMARY_DIRECTORY',str(tmp_path))
    (tmp_path/'31.json').write_text(json.dumps(payload))
    expected={key:payload.get(key) for key in SUMMARY_KEYS}
    assert await module.load_meeting_summary(31)==expected


@pytest.mark.information(7)
@pytest.mark.zoom(17)
@pytest.mark.parametrize('field,bad', [
 ('topics','bad'),('topics',[1]),('decisions',{}),('decisions',[False]),
 ('people_mentioned',[None]),('people_mentioned',['old string']),
 ('people_mentioned',[{'user_id':8}]),('people_mentioned',[person(True)]),
 ('not_applied',{}),('not_applied',[None]),
 ('not_applied',[{'task_id':21,'task_name':'old diagnostic','message':'old'}]),
 ('not_applied',[skipped(task_id=21)]),('not_applied',[skipped(task_history_id=22)]),
 ('not_applied',[skipped(task_name=None)]),('not_applied',[skipped(status='complete')]),
 ('not_applied',[skipped(assignees=['old name'])]),('not_applied',[skipped(due_date='2026-02-30')]),
 ('not_applied',[skipped(overview=None)]),('not_applied',[skipped(to_dos='step')]),
 ('not_applied',[skipped(to_dos=[1])]),
])
async def test_summary_invalid_field_keeps_valid_siblings(field,bad,tmp_path,monkeypatch):
    module=load('utils.information.meetings');monkeypatch.setenv('SUMMARY_DIRECTORY',str(tmp_path))
    payload=dict(topics=[],decisions=['keep'],people_mentioned=[],not_applied=[])
    payload[field]=bad;(tmp_path/'31.json').write_text(json.dumps(payload))
    assert await module.load_meeting_summary(31)==payload|{field:None}


@pytest.mark.information(7)
@pytest.mark.zoom(17)
async def test_summary_discards_error_reason_and_preserves_stored_names(tmp_path,monkeypatch):
    module=load('utils.information.meetings');monkeypatch.setenv('SUMMARY_DIRECTORY',str(tmp_path))
    payload=dict(topics=[],decisions=[],people_mentioned=[person(8)],not_applied=[skipped()],
                 error_reason='retired',tasks=[{'task_id':999}])
    (tmp_path/'31.json').write_text(json.dumps(payload))
    result=await module.load_meeting_summary(31)
    assert set(result)==set(SUMMARY_KEYS)
    assert result['people_mentioned']==[person(8)] and result['not_applied']==[skipped()]


@pytest.mark.information(7)
@pytest.mark.zoom(17)
@pytest.mark.parametrize('mode',['unset','blank','missing','unreadable','invalid-json','invalid-root','null-root','invalid-encoding'])
async def test_summary_unavailable_is_all_null(mode,tmp_path,monkeypatch):
    module=load('utils.information.meetings');monkeypatch.setenv('SUMMARY_DIRECTORY',str(tmp_path))
    file=tmp_path/'31.json'
    if mode=='unset':monkeypatch.delenv('SUMMARY_DIRECTORY',raising=False)
    elif mode=='blank':monkeypatch.setenv('SUMMARY_DIRECTORY','')
    elif mode=='invalid-json':file.write_text('{')
    elif mode=='invalid-root':file.write_text('[]')
    elif mode=='null-root':file.write_text('null')
    elif mode=='invalid-encoding':file.write_bytes(b'\xff')
    elif mode=='unreadable':
        # Raising at the file boundary works even when the test runs as a privileged user.
        def forbidden(*args,**kwargs):raise PermissionError('synthetic unreadable file')
        monkeypatch.setattr(Path,'open',forbidden)
    assert await module.load_meeting_summary(31)==dict.fromkeys(SUMMARY_KEYS)


@pytest.mark.information(7)
@pytest.mark.zoom(17)
async def test_summary_relative_path_uses_core_root_not_working_directory(tmp_path,monkeypatch):
    import os
    module=load('utils.information.meetings')
    core=Path(__file__).resolve().parents[1]
    monkeypatch.setenv('SUMMARY_DIRECTORY',os.path.relpath(tmp_path,core));monkeypatch.chdir(tmp_path.parent)
    (tmp_path/'31.json').write_text('{"topics":["correct root"]}')
    result=await module.load_meeting_summary(31)
    assert result['topics']==['correct root']


@pytest.mark.information(7)
@pytest.mark.zoom(17)
async def test_summary_cancellation_propagates(monkeypatch,tmp_path):
    module=load('utils.information.meetings');monkeypatch.setenv('SUMMARY_DIRECTORY',str(tmp_path))
    (tmp_path/'31.json').write_text('{}')
    patch_dependency(monkeypatch,module,'to_thread',AsyncMock(side_effect=asyncio.CancelledError()))
    with pytest.raises(asyncio.CancelledError):await module.load_meeting_summary(31)
