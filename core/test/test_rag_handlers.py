"""Every source-producing handler must wire indexing after its existing source commit."""
from unittest.mock import AsyncMock

import pytest

from information_support import Endpoint, api, patch_dependency, snapshot
from rag_support import resources

pytestmark=pytest.mark.rag

TASK_WRITES=['tasks/create','tasks/overview','tasks/to-dos','tasks/due-date','tasks/status','tasks/visibility','tasks/assignees']


@pytest.mark.parametrize('route',TASK_WRITES)
async def test_each_task_write_indexes_the_returned_snapshot_after_commit(route,monkeypatch):
    endpoint=Endpoint(monkeypatch,api(route));seen=[]
    endpoint.app.state.search=resources()
    async def index(pool,search,ids):
        assert pool is endpoint.db and search is endpoint.app.state.search
        assert endpoint.db.committed and endpoint.db.events.count('lease_enter')==endpoint.db.events.count('lease_exit')
        seen.extend(ids)
    patch_dependency(monkeypatch,endpoint.module,'embed_index_task_history',index,required=False)
    status,body=await endpoint.invoke()
    assert status==(201 if route=='tasks/create' else 204)
    assert seen==([101] if route=='tasks/create' else [102])
    if route=='tasks/create':assert body=={'task_id':21}


@pytest.mark.parametrize('route',['organizations/member-role','organizations/remove-member','organizations/leave','users/delete'])
async def test_membership_and_account_cleanup_snapshots_are_indexed(route,monkeypatch):
    endpoint=Endpoint(monkeypatch,api(route));endpoint.app.state.search=resources();seen=[]
    changes=[snapshot(task_id=21),snapshot(task_id=22)]
    if route=='organizations/member-role':
        endpoint.overrides['remove_user_assignments']=changes
    else:
        endpoint.overrides['remove_membership']=changes
        if route=='organizations/remove-member':endpoint.positions[8]='Member'
        else:endpoint.positions[7]='Member'
    if route=='users/delete':endpoint.overrides['list_user_organizations']=[dict(org_id=11,org_name='club',position='Member')]
    async def index(pool,search,ids):
        assert endpoint.db.committed and endpoint.db.released
        seen.extend(ids)
    patch_dependency(monkeypatch,endpoint.module,'embed_index_task_history',index,required=False)
    status,_=await endpoint.invoke()
    assert status==204 and len(seen)==2
    assert len(endpoint.named('insert_manual_snapshot'))==2


@pytest.mark.parametrize('apply',[False,True])
async def test_meeting_visibility_indexes_only_new_linked_task_histories(monkeypatch,apply):
    endpoint=Endpoint(monkeypatch,api('meetings/visibility'));endpoint.app.state.search=resources()
    endpoint.overrides['load_organization_tasks']=[snapshot(task_visibility='all')]
    index=AsyncMock();patch_dependency(monkeypatch,endpoint.module,'embed_index_task_history',index,required=False)
    args=dict(endpoint.api[5],apply_to_linked_tasks=apply)
    assert (await endpoint.invoke(args))[0]==204
    assert index.await_count==(1 if apply else 0)
    if apply:assert index.await_args.args[2]==[102]


@pytest.mark.parametrize('route',['tasks/delete','meetings/delete','organizations/delete'])
async def test_deletions_publish_source_ids_only_after_database_commit(monkeypatch,route,tmp_path):
    endpoint=Endpoint(monkeypatch,api(route));endpoint.app.state.search=resources()
    if route=='meetings/delete':
        transcript=tmp_path/'transcript'/'31.md'
        summary=tmp_path/'summary'/'31.json'
        transcript.parent.mkdir()
        summary.parent.mkdir()
        transcript.write_text('source')
        summary.write_text('{}')
        monkeypatch.setenv('TRANSCRIPT_DIRECTORY',str(transcript.parent))
        monkeypatch.setenv('SUMMARY_DIRECTORY',str(summary.parent))
    endpoint.overrides['load_one_task_full_history']=[snapshot(task_history_id=101),snapshot(task_history_id=102)]
    endpoint.overrides['load_organization_tasks']=[snapshot()]
    endpoint.overrides['load_organization_meetings']=[dict(meeting_id=31)]
    seen=[]
    async def publish(search,meeting_ids,history_ids,documents):
        assert endpoint.db.committed and endpoint.db.released
        assert documents==[]
        seen.append((set(meeting_ids),set(history_ids)))
    patch_dependency(monkeypatch,endpoint.module,'publish_keyword_changes',publish,required=False)
    assert (await endpoint.invoke())[0]==204
    expected=(set(),{101,102}) if route=='tasks/delete' else ({31},set()) if route=='meetings/delete' else ({31},{101,102})
    assert seen==[expected]
    if route=='meetings/delete':assert not transcript.exists() and not summary.exists()


async def test_manual_extraction_indexes_committed_tasks_without_changing_ready_status(tmp_path,monkeypatch):
    from summary_support import Endpoint as Summary
    endpoint=Summary(monkeypatch,tmp_path);seen=[]
    async def index(pool,search,ids):
        assert endpoint.db.committed and endpoint.db.released
        assert endpoint.statuses()[-1]=='ready'
        seen.extend(ids)
    patch_dependency(monkeypatch,endpoint.module,'embed_index_task_history',index,required=False)
    assert (await endpoint.invoke())[0]==204 and seen==[201]
    assert endpoint.statuses()==['ready']


async def test_zoom_source_is_ready_before_embedding_and_chunk_replacement_is_guarded(tmp_path,monkeypatch):
    from zoom_meeting_support import Endpoint as Zoom
    endpoint=Zoom(monkeypatch,'transcript',tmp_path);seen=[]
    async def index(pool,search,meeting_id,markdown,meeting_title):
        assert meeting_title=='User Defined Title'
        assert endpoint.app.state.meeting_guards=={31:'meeting-request'}
        assert endpoint.events[-1]=='lease_exit'
        assert 'status:ready' in endpoint.events
        assert (endpoint.path/'31.md').read_bytes()==markdown.encode()
        assert endpoint.called('delete_meeting_chunks')
        seen.append(meeting_id)
    patch_dependency(monkeypatch,endpoint.module,'embed_index_meeting_summary',index,required=False)
    result=await endpoint.invoke()
    assert result.status_code==204 and seen==[31]
    assert endpoint.app.state.meeting_guards=={}
