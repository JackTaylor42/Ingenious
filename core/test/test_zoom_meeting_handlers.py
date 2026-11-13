"""Unit branches for planned registration, selection, association, and guarded files."""
import asyncio
from pathlib import Path

import pytest
from fastapi import HTTPException

from zoom_meeting_support import CONFLICT, Endpoint, NUMBER
from zoom_support import load


@pytest.mark.zoom(9)
@pytest.mark.parametrize('number',[None,True,0,-1,10**11,2**63,'98765432101','987 6543 2101'])
async def test_check_rejects_invalid_number_before_zoom(monkeypatch,tmp_path,number):
    e=Endpoint(monkeypatch,'check',tmp_path)
    with pytest.raises(HTTPException) as error:await e.invoke({'zoom_number':number})
    assert error.value.status_code==422
    assert not e.called('check_zoom_access') and not e.called('load_zoom_meeting_candidates')


@pytest.mark.zoom(9)
@pytest.mark.parametrize('empty',[False,True])
async def test_check_returns_candidates_or_422_without_org_or_writes(monkeypatch,tmp_path,empty):
    e=Endpoint(monkeypatch,'check',tmp_path)
    if empty:e.dependencies['load_zoom_meeting_candidates'].return_value=[]
    if empty:
        with pytest.raises(HTTPException) as error:await e.invoke()
        assert error.value.status_code==422
    else:
        result=await e.invoke()
        assert len(result['meetings'])==1 and result['meetings'][0]['zoom_number']==NUMBER
    e.dependencies['load_zoom_meeting_candidates'].assert_awaited_once_with(e.client,e.access,'connected-host',NUMBER)
    assert not e.called('list_organization_members') and not e.called('insert_zoom_meeting')


@pytest.mark.zoom(9)
@pytest.mark.parametrize('field,value',[
    ('org_id',True),('org_id',2**31),('meeting_visibility','private'),
    ('title',None),('title','  '),
    ('zoom_number',0),('zoom_number',10**11),('occurrence_id',''),('occurrence_id',7),
])
async def test_add_rejects_invalid_input_before_provider_or_insert(monkeypatch,tmp_path,field,value):
    e=Endpoint(monkeypatch,'add',tmp_path)
    with pytest.raises(HTTPException) as error:await e.invoke(e.args|{field:value})
    assert error.value.status_code==422 and not e.called('load_zoom_registration')
    assert not e.called('insert_zoom_meeting')


@pytest.mark.zoom(9)
@pytest.mark.parametrize('position',['Leader','Executive','Member',None])
async def test_add_authority_and_user_title_with_fresh_zoom_values(monkeypatch,tmp_path,position):
    e=Endpoint(monkeypatch,'add',tmp_path)
    e.dependencies['list_organization_members'].return_value=[] if position is None else [{'user_id':7,'position':position}]
    if position not in ('Leader','Executive'):
        with pytest.raises(HTTPException) as error:await e.invoke()
        assert error.value.status_code==422 and not e.called('insert_zoom_meeting')
        return
    response=await e.invoke()
    assert response.status_code==201
    args=e.called('insert_zoom_meeting')[0].args
    assert 'User Defined Title' in args and 'Zoom title' not in args
    assert 'https://example.invalid/fresh' in args
    assert e.called('lock_organization') and len(e.called('list_organization_members'))>=2
    assert 'commit' in e.events


@pytest.mark.zoom(9)
async def test_add_rechecks_demoted_member_before_insertion(monkeypatch,tmp_path):
    e=Endpoint(monkeypatch,'add',tmp_path)
    e.dependencies['list_organization_members'].side_effect=[[{'user_id':7,'position':'Leader'}],[]]
    with pytest.raises(HTTPException) as error:await e.invoke()
    assert error.value.status_code==422 and not e.called('insert_zoom_meeting')


@pytest.mark.zoom(9)
@pytest.mark.parametrize('constraint,expected',[('meetings_pending_org_zoom_number_unique',409),('unrelated_unique',None)])
async def test_add_only_translates_named_pending_duplicate(monkeypatch,tmp_path,constraint,expected):
    from psycopg.errors import UniqueViolation
    from types import SimpleNamespace
    class Conflict(UniqueViolation):
        @property
        def diag(self):return SimpleNamespace(constraint_name=constraint)
    e=Endpoint(monkeypatch,'add',tmp_path)
    e.dependencies['insert_zoom_meeting'].side_effect=Conflict('synthetic conflict')
    with pytest.raises(HTTPException if expected else Conflict) as error:await e.invoke()
    if expected:assert error.value.status_code==expected
    assert 'rollback' in e.events


@pytest.mark.zoom(10)
@pytest.mark.parametrize('position',['Leader','Executive','Member',None])
@pytest.mark.parametrize('empty',[False,True])
async def test_sessions_derive_org_from_meeting_and_never_mutate(monkeypatch,tmp_path,position,empty):
    e=Endpoint(monkeypatch,'sessions',tmp_path)
    e.dependencies['list_organization_members'].return_value=[] if position is None else [{'user_id':7,'position':position}]
    if empty:e.dependencies['load_zoom_past_sessions'].return_value=[]
    if position not in ('Leader','Executive'):
        with pytest.raises(HTTPException) as error:await e.invoke()
        assert error.value.status_code==422 and not e.called('load_zoom_past_sessions')
    else:
        result=await e.invoke()
        assert len(result['sessions'])==(0 if empty else 1)
        assert 'selected_uuid' not in result and 'uuid' not in result
        assert e.called('list_organization_members')[0].args[1]==11
        e.dependencies['load_zoom_past_sessions'].assert_awaited_once_with(e.client,e.access,'connected-host',NUMBER)
    assert not e.called('associate_zoom_meeting_session') and not e.called('set_zoom_transcript_status')
    assert e.app.state.meeting_guards=={}


@pytest.mark.parametrize('operation',[
    pytest.param('sessions',marks=pytest.mark.zoom(10)),
    pytest.param('transcript',marks=pytest.mark.zoom(11)),
])
@pytest.mark.parametrize('meeting_id',[None,True,2**31,'31'])
async def test_manual_invalid_internal_id_is_rejected_before_zoom(monkeypatch,tmp_path,operation,meeting_id):
    e=Endpoint(monkeypatch,operation,tmp_path)
    with pytest.raises(HTTPException) as error:await e.invoke(e.args|{'meeting_id':meeting_id})
    assert error.value.status_code==422 and not e.called('check_zoom_access')
    assert e.app.state.meeting_guards=={}


@pytest.mark.parametrize('operation',[
    pytest.param('sessions',marks=pytest.mark.zoom(10)),
    pytest.param('transcript',marks=pytest.mark.zoom(11)),
])
async def test_missing_internal_meeting_is_unavailable_and_releases_guard(monkeypatch,tmp_path,operation):
    e=Endpoint(monkeypatch,operation,tmp_path)
    e.dependencies['load_meeting_row'].side_effect=None;e.dependencies['load_meeting_row'].return_value=None
    with pytest.raises(HTTPException) as error:await e.invoke()
    assert error.value.status_code==422 and not e.called('check_zoom_access')
    assert e.app.state.meeting_guards=={}


@pytest.mark.zoom(11)
@pytest.mark.parametrize('uuid',[None,False,7,'','  '])
async def test_transcript_rejects_invalid_uuid_before_zoom(monkeypatch,tmp_path,uuid):
    e=Endpoint(monkeypatch,'transcript',tmp_path)
    with pytest.raises(HTTPException) as error:await e.invoke(e.args|{'uuid':uuid})
    assert error.value.status_code==422 and not e.called('check_zoom_access')
    assert e.app.state.meeting_guards=={}


@pytest.mark.zoom(11)
@pytest.mark.parametrize('state',['processed','ordinary','nonmember','busy'])
async def test_transcript_admission_rejects_before_association(monkeypatch,tmp_path,state):
    e=Endpoint(monkeypatch,'transcript',tmp_path)
    if state=='processed':e.row['summary_status']='ready'
    if state=='ordinary':e.dependencies['list_organization_members'].return_value=[{'user_id':7,'position':'Member'}]
    if state=='nonmember':e.dependencies['list_organization_members'].return_value=[]
    if state=='busy':e.app.state.meeting_guards[31]='other-owner'
    with pytest.raises(HTTPException) as error:await e.invoke()
    expected=409 if state in ('processed','busy') else 422
    assert error.value.status_code==expected
    if state=='processed':assert error.value.detail=='Meeting has already been processed.'
    if state=='busy':assert error.value.detail=='Transcript retrieval is already in progress.'
    assert len(e.called('load_zoom_past_session'))==(0 if state=='busy' else 1)
    assert len(e.called('list_organization_members'))==(0 if state=='busy' else 1)
    assert not e.called('associate_zoom_meeting_session') and not list(e.path.iterdir())
    assert e.app.state.meeting_guards==({31:'other-owner'} if state=='busy' else {})
    assert e.app.state.chat_guards=={7:'chat-owner'}


@pytest.mark.zoom(11)
@pytest.mark.parametrize('field,value',[('id',1),('host_id','other')])
async def test_transcript_rechecks_session_identity_before_association(monkeypatch,tmp_path,field,value):
    e=Endpoint(monkeypatch,'transcript',tmp_path);e.verified[field]=value
    with pytest.raises(HTTPException) as error:await e.invoke()
    assert (error.value.status_code,error.value.detail)==(422,'Zoom meeting is unavailable.')
    assert not e.called('list_organization_members') and not e.called('lock_organization')
    assert not e.called('associate_zoom_meeting_session') and not e.called('load_zoom_meeting_summary')
    assert e.app.state.meeting_guards=={}


@pytest.mark.zoom(11)
async def test_transcript_duplicate_uuid_rolls_back_before_status_file_or_summary(monkeypatch,tmp_path):
    e=Endpoint(monkeypatch,'transcript',tmp_path)
    e.dependencies['associate_zoom_meeting_session'].side_effect=None
    e.dependencies['associate_zoom_meeting_session'].return_value=None
    existing=e.path/'31.md';existing.write_text('previous transcript')
    with pytest.raises(HTTPException) as error:await e.invoke()
    assert (error.value.status_code,error.value.detail)==(409,CONFLICT)
    assert not e.called('load_zoom_meeting_summary') and not e.called('set_zoom_transcript_status')
    assert existing.read_text()=='previous transcript' and e.app.state.meeting_guards=={}


@pytest.mark.zoom(11)
async def test_missing_row_during_association_never_fetches_summary(monkeypatch,tmp_path):
    e=Endpoint(monkeypatch,'transcript',tmp_path)
    e.dependencies['associate_zoom_meeting_session'].side_effect=None
    e.dependencies['associate_zoom_meeting_session'].return_value=0
    with pytest.raises(HTTPException) as error:await e.invoke()
    assert error.value.status_code==422 and not e.called('load_zoom_meeting_summary')
    assert e.app.state.meeting_guards=={}


@pytest.mark.zoom(12)
@pytest.mark.parametrize('status',['pending','ready','error'])
@pytest.mark.parametrize('summary_status',['pending','error'])
async def test_transcript_all_eligible_states_replace_one_file_then_commit_ready(monkeypatch,tmp_path,status,summary_status):
    e=Endpoint(monkeypatch,'transcript',tmp_path)
    e.row.update(transcript_status=status,summary_status=summary_status,meeting_zoom_uuid='previous')
    target=e.path/'31.md';target.write_text('old text')
    other=e.path/'32.md';other.write_text('untouched')
    response=await e.invoke()
    assert response.status_code==204 and response.body==b''
    assert target.read_text()=='# Original\nZoom summary text\n' and other.read_text()=='untouched'
    assert e.events.index('associate')<e.events.index('summary')<e.events.index('status:ready')
    assert e.events[-2:]==['commit','lease_exit']
    assert len(e.called('check_zoom_access'))==2 and e.called('lock_organization')
    assert e.app.state.meeting_guards=={} and e.app.state.chat_guards=={7:'chat-owner'}
    assert sorted(p.name for p in e.path.iterdir())==['31.md','32.md']


@pytest.mark.zoom(12)
@pytest.mark.parametrize('content',[None,7,'',' \n'])
async def test_bad_summary_content_attempts_error_after_committed_association(monkeypatch,tmp_path,content):
    e=Endpoint(monkeypatch,'transcript',tmp_path)
    e.dependencies['load_zoom_meeting_summary'].side_effect=None
    e.dependencies['load_zoom_meeting_summary'].return_value={'meeting_uuid':'actual','summary_content':content}
    with pytest.raises(HTTPException) as error:await e.invoke()
    assert error.value.status_code==400 and e.called('associate_zoom_meeting_session')
    assert e.called('set_zoom_transcript_status')[-1].args[-1]=='error'
    assert not list(e.path.iterdir()) and e.app.state.meeting_guards=={}


@pytest.mark.zoom(12)
@pytest.mark.parametrize('failure',['access-before','verification','access-after','summary','file','ready','error-record'])
async def test_failure_boundary_preserves_association_and_releases_guard(monkeypatch,tmp_path,failure):
    e=Endpoint(monkeypatch,'transcript',tmp_path)
    if failure=='access-before':
        e.dependencies['check_zoom_access'].side_effect=HTTPException(403,'Zoom authorization required.')
    elif failure=='verification':
        e.dependencies['load_zoom_past_session'].side_effect=HTTPException(422,'Zoom meeting is unavailable.')
    elif failure=='access-after':
        e.dependencies['check_zoom_access'].side_effect=[{'access_token':e.access,'issuer_user_id':'connected-host'},
                                                      HTTPException(403,'Zoom authorization required.')]
    elif failure in ('summary','error-record'):
        e.dependencies['load_zoom_meeting_summary'].side_effect=HTTPException(422,'Zoom summary is unavailable.')
        if failure=='error-record':e.dependencies['set_zoom_transcript_status'].side_effect=RuntimeError('synthetic error recording failure')
    elif failure=='file':
        blocked=tmp_path/'not-a-directory';blocked.write_text('block')
        monkeypatch.setenv('TRANSCRIPT_DIRECTORY',str(blocked/'child'))
    elif failure=='ready':
        async def fail_ready(*args):
            if args[-1]=='ready':raise RuntimeError('synthetic ready failure')
            return 1
        e.dependencies['set_zoom_transcript_status'].side_effect=fail_ready
    with pytest.raises((HTTPException,RuntimeError,OSError)) as error:await e.invoke()
    if failure in ('access-before','verification'):
        assert not e.called('associate_zoom_meeting_session') and not e.called('set_zoom_transcript_status')
    else:
        assert e.called('associate_zoom_meeting_session')
        assert e.called('set_zoom_transcript_status')[-1].args[-1]=='error'
    if failure=='error-record':
        assert isinstance(error.value,HTTPException) and error.value.status_code==422
    if failure=='file':
        assert isinstance(error.value,OSError)
    assert e.app.state.meeting_guards=={} and e.app.state.chat_guards=={7:'chat-owner'}


@pytest.mark.zoom(12)
@pytest.mark.parametrize('where',['verification','summary'])
async def test_cancellation_releases_guard_without_claiming_ready(monkeypatch,tmp_path,where):
    e=Endpoint(monkeypatch,'transcript',tmp_path)
    e.dependencies['load_zoom_past_session' if where=='verification' else 'load_zoom_meeting_summary'].side_effect=asyncio.CancelledError()
    with pytest.raises(asyncio.CancelledError):await e.invoke()
    assert e.app.state.meeting_guards=={} and not list(e.path.iterdir())
    assert all(call.args[-1]!='ready' for call in e.called('set_zoom_transcript_status'))


@pytest.mark.zoom(12)
async def test_same_meeting_is_busy_while_another_request_holds_guard(monkeypatch,tmp_path):
    e=Endpoint(monkeypatch,'transcript',tmp_path);entered=asyncio.Event();release=asyncio.Event()
    async def verify(*args):
        entered.set();await release.wait();return e.verified
    e.dependencies['load_zoom_past_session'].side_effect=verify
    async with asyncio.TaskGroup() as group:
        first=group.create_task(e.invoke())
        try:
            async with asyncio.timeout(3):await entered.wait()
            with pytest.raises(HTTPException) as error:await e.invoke()
            assert error.value.status_code==409 and e.app.state.meeting_guards[31]
        finally:release.set()
    assert first.result().status_code==204 and e.app.state.meeting_guards=={}


@pytest.mark.zoom(12)
async def test_permission_loss_after_association_does_not_add_final_recheck(monkeypatch,tmp_path):
    e=Endpoint(monkeypatch,'transcript',tmp_path)
    original=e.dependencies['load_zoom_meeting_summary'].side_effect
    async def summary(*args):
        e.dependencies['list_organization_members'].side_effect=AssertionError('No permission recheck after association')
        return await original(*args)
    e.dependencies['load_zoom_meeting_summary'].side_effect=summary
    assert (await e.invoke()).status_code==204


@pytest.mark.zoom(12)
@pytest.mark.parametrize('directory',[None,'','  '])
async def test_missing_transcript_configuration_is_controlled(monkeypatch,tmp_path,directory):
    e=Endpoint(monkeypatch,'transcript',tmp_path)
    if directory is None:monkeypatch.delenv('TRANSCRIPT_DIRECTORY')
    else:monkeypatch.setenv('TRANSCRIPT_DIRECTORY',directory)
    with pytest.raises(HTTPException) as error:await e.invoke()
    assert error.value.status_code==500 and e.app.state.meeting_guards=={}


@pytest.mark.zoom(12)
async def test_relative_directory_resolves_under_core_independently_of_cwd(monkeypatch,tmp_path):
    import secrets
    e=Endpoint(monkeypatch,'transcript',tmp_path)
    core=Path(load('main').__file__).resolve().parent
    relative='test/.transcript-check-'+secrets.token_hex(8)
    target=core/relative
    monkeypatch.setenv('TRANSCRIPT_DIRECTORY',relative)
    monkeypatch.chdir(tmp_path)
    try:
        assert (await e.invoke()).status_code==204
        assert (target/'31.md').read_text()=='# Original\nZoom summary text\n'
        assert not (tmp_path/relative).exists()
    finally:
        if target.exists():
            for child in target.iterdir():child.unlink()
            target.rmdir()


@pytest.mark.zoom(12)
@pytest.mark.parametrize('cancellations',[1,2])
async def test_cancellation_keeps_guard_until_started_atomic_replace_finishes(monkeypatch,tmp_path,cancellations):
    import os
    import threading
    e=Endpoint(monkeypatch,'transcript',tmp_path)
    started=threading.Event();release=threading.Event();replace=os.replace
    def blocking(source,destination,*args,**kwargs):
        started.set()
        assert release.wait(3),'Test must release the controlled file write'
        return replace(source,destination,*args,**kwargs)
    monkeypatch.setattr(os,'replace',blocking)
    task=asyncio.create_task(e.invoke())
    try:
        async with asyncio.timeout(3):
            while not started.is_set():
                assert not task.done(),'Retrieval must reach the controlled atomic replacement'
                await asyncio.sleep(0)
        for _ in range(cancellations):
            task.cancel()
            await asyncio.sleep(0)
            assert e.app.state.meeting_guards.get(31)=='meeting-request'
        with pytest.raises(HTTPException) as error:await e.invoke()
        assert error.value.status_code==409
    finally:
        release.set()
        try:
            await task
        except asyncio.CancelledError:
            pass
    assert e.app.state.meeting_guards=={}


@pytest.mark.zoom(12)
@pytest.mark.parametrize('boundary',['ready-rowcount','ready-commit'])
async def test_file_saved_but_database_completion_failure_attempts_error_without_removing_file(monkeypatch,tmp_path,boundary):
    e=Endpoint(monkeypatch,'transcript',tmp_path)
    if boundary=='ready-rowcount':
        async def status(*args):
            return 0 if args[-1]=='ready' else 1
        e.dependencies['set_zoom_transcript_status'].side_effect=status
    else:
        original=e.db.boundary;failed=False
        def fail_commit(name):
            nonlocal failed
            if name=='commit' and not failed and any(c.args[-1]=='ready' for c in e.called('set_zoom_transcript_status')):
                failed=True
                raise RuntimeError('synthetic final commit failure')
            original(name)
        e.db.boundary=fail_commit
    with pytest.raises((HTTPException,RuntimeError)):
        await e.invoke()
    assert (e.path/'31.md').read_text()=='# Original\nZoom summary text\n'
    assert e.called('set_zoom_transcript_status')[-1].args[-1]=='error'
    assert e.app.state.meeting_guards=={}


@pytest.mark.zoom(12)
async def test_changed_connection_host_before_summary_fetch_is_rejected(monkeypatch,tmp_path):
    e=Endpoint(monkeypatch,'transcript',tmp_path)
    e.dependencies['check_zoom_access'].side_effect=[
        {'access_token':e.access,'issuer_user_id':'connected-host'},
        {'access_token':e.access,'issuer_user_id':'different-host'}]
    with pytest.raises(HTTPException) as error:await e.invoke()
    assert error.value.status_code==422 and not e.called('load_zoom_meeting_summary')
    assert e.called('set_zoom_transcript_status')[-1].args[-1]=='error'
    assert e.app.state.meeting_guards=={}


@pytest.mark.zoom(11)
@pytest.mark.parametrize('change',['deleted','processed','demoted'])
async def test_association_rechecks_local_state_after_provider_verification(monkeypatch,tmp_path,change):
    e=Endpoint(monkeypatch,'transcript',tmp_path)
    if change=='demoted':
        original=e.dependencies['load_zoom_past_session'].side_effect
        async def demote(*args):
            e.dependencies['list_organization_members'].return_value=[]
            return original(*args)
        e.dependencies['load_zoom_past_session'].side_effect=demote
    else:
        e.dependencies['load_meeting_row'].side_effect=[e.row,None if change=='deleted' else e.row|{'summary_status':'ready'}]
    with pytest.raises(HTTPException) as error:await e.invoke()
    assert error.value.status_code==(409 if change=='processed' else 422)
    if change=='deleted':
        e.dependencies['list_organization_members'].assert_not_awaited()
    else:
        e.dependencies['list_organization_members'].assert_awaited_once_with(e.db,11,[7])
    e.dependencies['lock_organization'].assert_awaited_once_with(e.db,11)
    if change!='demoted':
        assert [call.args for call in e.called('load_meeting_row')]==[(e.db,31),(e.db,31)]
    assert not e.called('associate_zoom_meeting_session') and not e.called('load_zoom_meeting_summary')
    assert not list(e.path.iterdir()) and e.app.state.meeting_guards=={}


@pytest.mark.zoom(12)
async def test_missing_row_during_error_recording_preserves_original_failure(monkeypatch,tmp_path,caplog):
    e=Endpoint(monkeypatch,'transcript',tmp_path)
    e.dependencies['load_zoom_meeting_summary'].side_effect=HTTPException(422,'Zoom summary is unavailable.')
    e.dependencies['set_zoom_transcript_status'].side_effect=None
    e.dependencies['set_zoom_transcript_status'].return_value=0
    with pytest.raises(HTTPException) as error:await e.invoke()
    assert (error.value.status_code,error.value.detail)==(422,'Zoom summary is unavailable.')
    assert 'Zoom summary error status could not be saved.' in caplog.text
    assert e.app.state.meeting_guards=={}


@pytest.mark.zoom(12)
async def test_unexpected_transcript_error_is_logged_once_by_shared_http_handler(monkeypatch,tmp_path,caplog):
    import json
    import logging
    from support import asgi_call
    e=Endpoint(monkeypatch,'transcript',tmp_path)
    e.dependencies['load_zoom_meeting_summary'].side_effect=RuntimeError('synthetic transcript failure')
    app=load('main').app
    for name,value in vars(e.app.state).items():
        monkeypatch.setattr(app.state,name,value,raising=False)
    with caplog.at_level(logging.ERROR):
        frames=await asgi_call(app,{'user_id':7,'args':e.args},path='/zoom/meeting/transcript')
    assert frames[0]['status']==500
    body=b''.join(frame.get('body',b'') for frame in frames)
    assert json.loads(body)=={'detail':'Internal server error.'}
    errors=[record for record in caplog.records if record.levelno>=logging.ERROR]
    assert len(errors)==1 and errors[0].getMessage()=='Unexpected backend error.'
    assert errors[0].error_type=='RuntimeError'
    assert e.called('set_zoom_transcript_status')[-1].args[-1]=='error'
    assert e.app.state.meeting_guards=={}
