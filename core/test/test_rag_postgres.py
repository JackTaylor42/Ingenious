"""Native PostgreSQL/pgvector contracts; only a dedicated TEST_DATABASE_DSN is permitted."""
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

import pytest

from rag_support import function, hit, identity, load, prepared, tokenizer, vector
from test_custom_roles import app, org_api
from test_postgres import postgres, create_organization, second_user
from test_information_postgres import add_meeting, add_task

pytestmark=[pytest.mark.rag,pytest.mark.database,pytest.mark.integration]


async def chunked_task(p,org,versions):
    task,ids=await add_task(p,org,versions)
    chunks=[]
    async with p.pool.connection() as connection:
        for history_id in ids:
            rows=await function(load('chunks'),'save_task_chunks')(connection,history_id,[prepared('task passage')])
            chunks.extend(dict(row,source_type='task',parent_id=history_id,task_id=task) for row in rows)
    return task,ids,chunks


@pytest.mark.parametrize('source',['task','meeting'])
async def test_native_generated_ids_and_composite_source_constraints(postgres,source):
    p=postgres;org=await create_organization(p);module=load('chunks')
    if source=='task':_,ids=await add_task(p,org,[{}]);parent=ids[0]
    else:parent=await add_meeting(p,org,transcript_status='ready')
    function_=function(module,'save_task_chunks' if source=='task' else 'save_meeting_chunks')
    async with p.pool.connection() as connection:
        first=await function_(connection,parent,[prepared('first')])
        second=await function_(connection,parent,[prepared('second',10)])
    assert len(first)==len(second)==1
    assert isinstance(first[0]['chunk_id'],int) and second[0]['chunk_id']>first[0]['chunk_id']
    assert (first[0]['start_index'],first[0]['end_index'])==(0,5)


@pytest.mark.parametrize('source',['task','meeting'])
@pytest.mark.parametrize('defect',['negative-start','empty-range','wrong-dimension','null-vector','missing-parent'])
async def test_native_schema_rejects_invalid_chunks(postgres,source,defect):
    import psycopg
    p=postgres;org=await create_organization(p);module=load('chunks')
    if source=='task':_,ids=await add_task(p,org,[{}]);parent=ids[0]
    else:parent=await add_meeting(p,org,transcript_status='ready')
    row=prepared()
    if defect=='negative-start':row['start_index']=-1
    if defect=='empty-range':row['end_index']=row['start_index']
    if defect=='wrong-dimension':row['embedding']=[1.0]*383
    if defect=='null-vector':row['embedding']=None
    if defect=='missing-parent':parent=2**31-1
    with pytest.raises((psycopg.Error,ValueError,TypeError)):
        async with p.pool.connection() as connection:
            await function(module,'save_task_chunks' if source=='task' else 'save_meeting_chunks')(connection,parent,[row])


async def test_native_task_source_range_is_unique_without_replacing_original(postgres):
    import psycopg
    p=postgres;org=await create_organization(p);task,ids,chunks=await chunked_task(p,org,[{}])
    with pytest.raises(psycopg.IntegrityError):
        async with p.pool.connection() as connection:
            await function(load('chunks'),'save_task_chunks')(connection,ids[0],[prepared('task passage')])
    async with p.pool.connection() as connection:
        scope=await function(load('retrieval'),'load_search_scope')(connection,p.user)
        assert len(await function(load('chunks'),'load_chunks')(connection,scope,[identity(chunks[0])]))==1


@pytest.mark.parametrize('source',['task','meeting'])
async def test_native_second_bad_chunk_rolls_back_entire_source_batch(postgres,source):
    import psycopg
    p=postgres;org=await create_organization(p);module=load('chunks')
    if source=='task':_,ids=await add_task(p,org,[{}]);parent=ids[0]
    else:parent=await add_meeting(p,org,transcript_status='ready')
    function_=function(module,'save_task_chunks' if source=='task' else 'save_meeting_chunks')
    with pytest.raises(psycopg.Error):
        async with p.pool.connection() as connection:
            await function_(connection,parent,[prepared('valid'),prepared('bad')|dict(start_index=8,end_index=2)])
    table,column=('task_chunks','task_history_id') if source=='task' else ('meeting_chunks','meeting_id')
    from psycopg import sql
    async with p.pool.connection() as connection:
        count=await (await connection.execute(sql.SQL('SELECT count(*) AS count FROM {} WHERE {}=%s').format(sql.Identifier(table),sql.Identifier(column)),(parent,))).fetchone()
    assert count['count']==0


async def test_native_latest_task_visibility_controls_all_old_history_chunks(postgres, org_api):
    p = postgres
    org = await org_api.register()
    member = await org_api.join(org)
    role = await org_api.role(org, 'reviewer')
    task, ids, _ = await chunked_task(p, org, [
        dict(task_visibility=None), dict(task_visibility=[role])])
    private = await add_meeting(p, org, transcript_status='ready', meeting_visibility=[role])
    public = await add_meeting(p, org, transcript_status='ready', meeting_visibility=None)
    async with p.pool.connection() as connection:
        for meeting in (private, public):
            await load('chunks').save_meeting_chunks(connection, meeting, [prepared()])

    async def visible_rows(user):
        async with p.pool.connection() as connection:
            keys = await load('chunks').load_visible_chunk_keys(connection, user, org_id=org)
        rows = await load('retrieval').semantic_search_chunks(
            p.pool, user, vector(), org_id=org, caller_timezone=ZoneInfo('UTC'))
        assert {(row['source_type'], row['parent_id'], row['chunk_id']) for row in rows} == set(keys)
        return rows

    before = await visible_rows(member)
    assert [(row['source_type'], row['parent_id']) for row in before] == [('meeting', public)]
    assert await org_api.assign(org, member, role) == (204, None)
    for user in (member, p.user):
        after = await visible_rows(user)
        assert {row['parent_id'] for row in after if row['source_type'] == 'meeting'} == {private, public}
        assert {row['task_history_id'] for row in after if row['task_id'] == task} == set(ids)
    assert await org_api.assign(org, member, 2) == (204, None)
    after_revoke = await visible_rows(member)
    assert [(row['source_type'], row['parent_id']) for row in after_revoke] == [('meeting', public)]


async def test_native_task_visibility_is_independent_of_source_meeting_and_foreign_org(postgres):
    p=postgres;org=await create_organization(p);foreign=await create_organization(p);member=await second_user(p)
    async with p.pool.connection() as connection:
        await connection.execute("INSERT INTO belongs (user_id,org_id,position) VALUES (%s,%s,'Member')",(member,org))
    private=await add_meeting(p,org,transcript_status='ready',meeting_visibility='executives')
    task,ids,chunks=await chunked_task(p,org,[dict(meeting_id=private,task_visibility='all')])
    await chunked_task(p,foreign,[dict(task_visibility='all')])
    async with p.pool.connection() as connection:
        await function(load('chunks'),'save_meeting_chunks')(connection,private,[prepared()])
        scope=await function(load('retrieval'),'load_search_scope')(connection,member)
        visible=await function(load('chunks'),'load_chunks')(connection,scope,[identity(chunks[0])])
    rows=await function(load('retrieval'),'semantic_search_chunks')(p.pool,scope,vector(),caller_timezone=ZoneInfo('UTC'))
    assert len(rows)==len(visible)==1 and rows[0]['task_id']==task


async def test_native_snapshot_assignee_due_date_and_local_creation_filters(postgres):
    p=postgres;org=await create_organization(p)
    timestamp=datetime(2026,1,1,2,30,tzinfo=UTC)
    task,ids,chunks=await chunked_task(p,org,[
        dict(assignees=[8],due_date=date(2026,2,1),task_history_ts=timestamp),
        dict(assignees=[7],due_date=None,task_history_ts=datetime(2026,1,2,12,tzinfo=UTC))])
    async with p.pool.connection() as connection:
        scope=await function(load('retrieval'),'load_search_scope')(connection,p.user)
    filters=dict(org_id=org,creation_start_date=date(2025,12,31),creation_end_date=date(2025,12,31),
                 due_start_date=date(2026,2,1),due_end_date=date(2026,2,1),assignee_ids=[8,999],
                 caller_timezone=ZoneInfo('America/Detroit'))
    rows=await function(load('retrieval'),'semantic_search_chunks')(p.pool,scope,vector(),**filters)
    assert len(rows)==1 and rows[0]['parent_id']==ids[0]
    filters['assignee_ids']=[7]
    assert await load('retrieval').semantic_search_chunks(p.pool,scope,vector(),**filters)==[]
    filters.update(assignee_ids=[8],caller_timezone=ZoneInfo('UTC'))
    assert await load('retrieval').semantic_search_chunks(p.pool,scope,vector(),**filters)==[]


@pytest.mark.parametrize('filters,expected',[
    ({'creation_start_date':date(2026,1,2)},[1,2,3]),
    ({'creation_end_date':date(2026,1,2)},[0,1]),
    ({'creation_start_date':date(2026,1,2),'creation_end_date':date(2026,1,2)},[1]),
    ({'due_start_date':date(2026,2,2)},[1,2]),
    ({'due_end_date':date(2026,2,2)},[0,1]),
    ({'due_start_date':date(2026,2,2),'due_end_date':date(2026,2,2)},[1]),
])
async def test_native_independent_date_bounds_are_inclusive_and_due_filter_excludes_null(postgres,filters,expected):
    p=postgres;org=await create_organization(p);histories=[]
    for index in range(4):
        _,ids,_=await chunked_task(p,org,[dict(task_history_ts=datetime(2026,1,index+1,12,tzinfo=UTC),
            due_date=date(2026,2,index+1) if index<3 else None)])
        histories.append(ids[0])
    async with p.pool.connection() as connection:
        scope=await function(load('retrieval'),'load_search_scope')(connection,p.user)
    rows=await function(load('retrieval'),'semantic_search_chunks')(p.pool,scope,vector(),caller_timezone=ZoneInfo('UTC'),**filters)
    assert {row['task_history_id'] for row in rows}=={histories[index] for index in expected}


async def test_native_semantic_initial_100_limit_precedes_history_restriction(postgres):
    p=postgres;org=await create_organization(p)
    task,ids=await add_task(p,org,[{}])
    parts=[prepared('same',i*5) for i in range(130)]
    async with p.pool.connection() as connection:
        saved=await function(load('chunks'),'save_task_chunks')(connection,ids[0],parts)
        scope=await function(load('retrieval'),'load_search_scope')(connection,p.user)
    rows=await function(load('retrieval'),'semantic_search_chunks')(p.pool,scope,vector(),caller_timezone=ZoneInfo('UTC'),candidate_limit=100)
    assert len(rows)==100 and [r['chunk_id'] for r in rows]==sorted(r['chunk_id'] for r in saved)[:100]


async def test_native_semantic_scores_use_cosine_and_retain_negative_matches(postgres):
    p=postgres;org=await create_organization(p);task,ids=await add_task(p,org,[{}])
    parts=[prepared('strong',0),prepared('orthogonal',20)|dict(embedding=vector(1)),
           prepared('opposite',40)|dict(embedding=vector(0,-1))]
    async with p.pool.connection() as connection:
        saved=await function(load('chunks'),'save_task_chunks')(connection,ids[0],parts)
        scope=await function(load('retrieval'),'load_search_scope')(connection,p.user)
    rows=await function(load('retrieval'),'semantic_search_chunks')(p.pool,scope,vector(),caller_timezone=ZoneInfo('UTC'))
    assert [row['chunk_id'] for row in rows]==[row['chunk_id'] for row in saved]
    assert [row['rank'] for row in rows]==[1,2,3]
    assert [row['score'] for row in rows]==pytest.approx([1,0,-1])
    assert all(not {'text','overview','to_dos','task_name','org_name'} & row.keys() for row in rows)


async def test_native_ready_meetings_and_both_types_compete_in_one_limit(postgres):
    p=postgres;org=await create_organization(p)
    _,ids,chunks=await chunked_task(p,org,[{}])
    ready=await add_meeting(p,org,transcript_status='ready');pending=await add_meeting(p,org,transcript_status='pending')
    async with p.pool.connection() as connection:
        await function(load('chunks'),'save_meeting_chunks')(connection,ready,[prepared()])
        await load('chunks').save_meeting_chunks(connection,pending,[prepared()])
        scope=await function(load('retrieval'),'load_search_scope')(connection,p.user)
    rows=await function(load('retrieval'),'semantic_search_chunks')(p.pool,scope,vector(),caller_timezone=ZoneInfo('UTC'),candidate_limit=1)
    assert len(rows)==1 and rows[0]['source_type']=='meeting' and rows[0]['parent_id']==ready


async def test_native_deletion_cascades_chunks_but_preserves_meeting_task_history(postgres):
    p=postgres;org=await create_organization(p);meeting=await add_meeting(p,org,transcript_status='ready')
    task,ids,chunks=await chunked_task(p,org,[dict(meeting_id=meeting)])
    async with p.pool.connection() as connection:
        await function(load('chunks'),'save_meeting_chunks')(connection,meeting,[prepared()])
        await load('utils.db.meetings').delete_meeting(connection,meeting)
    async with p.pool.connection() as connection:
        assert len(await function(load('tasks'),'load_task_histories')(connection,ids))==1
        scope=await function(load('retrieval'),'load_search_scope')(connection,p.user)
        keys=await function(load('chunks'),'load_visible_chunk_keys')(connection,scope)
        assert any(identity(row)==identity(chunks[0]) for row in keys)
        await load('tasks').delete_task(connection,task)
    async with p.pool.connection() as connection:
        assert await function(load('chunks'),'load_chunks')(connection,scope,[identity(chunks[0])])==[]


async def test_native_task_history_lookup_uses_history_ids_not_task_ids(postgres):
    p=postgres;org=await create_organization(p);task,ids=await add_task(p,org,[{},{}])
    other,other_ids=await add_task(p,org,[{}])
    async with p.pool.connection() as connection:
        rows=await function(load('tasks'),'load_task_histories')(connection,[ids[0],other_ids[0],2**31-1])
    assert {row['task_history_id'] for row in rows}=={ids[0],other_ids[0]}
    assert {row['task_id'] for row in rows}=={task,other}


async def test_native_passage_recovery_uses_task_characters_meeting_bytes_and_local_metadata(postgres,tmp_path):
    from rag_support import hit
    p=postgres;org=await create_organization(p);stamp=datetime(2026,1,1,2,30,tzinfo=UTC)
    task,ids=await add_task(p,org,[dict(overview='before 世界 after',task_history_ts=stamp),dict(overview='current text')])
    async with p.pool.connection() as connection:
        history=(await function(load('tasks'),'load_task_histories')(connection,[ids[0]]))[0]
    text=function(load('chunking'),'render_task_snapshot')(history)
    start=text.index('世界');part=prepared('世界',start)
    meeting=await add_meeting(p,org,transcript_status='ready')
    raw='## Café\r\n世界 👩🏽‍💻\r\n'.encode();offset=len('## Café\r\n'.encode())
    (tmp_path/f'{meeting}.md').write_bytes(raw)
    async with p.pool.connection() as connection:
        task_rows=await function(load('chunks'),'save_task_chunks')(connection,ids[0],[part])
        meeting_rows=await load('chunks').save_meeting_chunks(connection,meeting,[
            dict(start_index=offset,end_index=len(raw),heading='Café',subheading=None,text=raw[offset:].decode(),embedding=vector())])
    selected=[hit(task_rows[0]['chunk_id'],task=task,parent=ids[0],start_index=start,end_index=start+2,chunk_ids=[task_rows[0]['chunk_id']]),
              hit(meeting_rows[0]['chunk_id'],source='meeting',parent=meeting,start_index=offset,end_index=len(raw),heading='Café',chunk_ids=[meeting_rows[0]['chunk_id']])]
    passages=await function(load('chunks'),'load_chunk_passages')(p.pool,selected,tmp_path,ZoneInfo('America/Detroit'))
    task_result=next(row for row in passages if row['Source type']=='task')
    meeting_result=next(row for row in passages if row['Source type']=='meeting')
    assert '世界' in task_result['Passage text'] and task_result['Snapshot status']=='historical'
    assert 'historical' in task_result['Passage text'].lower()
    assert task_result['Organization ID']==org and task_result['Task ID']==task
    assert datetime.fromisoformat(str(task_result['Snapshot recorded at'])).date()==date(2025,12,31)
    assert meeting_result['Passage text']==raw[offset:].decode() and meeting_result['Meeting ID']==meeting
    assert all(not {'chunk_id','chunk_ids'} & row.keys() for row in passages)
    (tmp_path/f'{meeting}.md').unlink()
    remaining=await load('chunks').load_chunk_passages(p.pool,selected,tmp_path,ZoneInfo('UTC'))
    assert len(remaining)==1 and remaining[0]['Source type']=='task'


@pytest.mark.parametrize('status',['complete','incomplete'])
@pytest.mark.parametrize('due_date',[None,date(2026,11,20)])
@pytest.mark.parametrize('snapshot_status',['current','historical'])
@pytest.mark.parametrize('produced_by',['meeting','manual edition'])
async def test_native_task_passage_returns_its_own_metadata(postgres,tmp_path,status,due_date,snapshot_status,produced_by):
    p=postgres;org=await create_organization(p)
    meeting=await add_meeting(p,org,transcript_status='ready')
    assignees=[] if produced_by=='meeting' else [p.user]
    target=dict(status=status,due_date=due_date,overview='selected snapshot',assignees=assignees,
                task_visibility='executives',meeting_id=meeting if produced_by=='meeting' else None)
    other=dict(status='incomplete' if status=='complete' else 'complete',
               due_date=date(2026,12,1) if due_date is None else None,overview='other snapshot',
               assignees=[p.user] if produced_by=='meeting' else [],task_visibility='all',
               meeting_id=None if produced_by=='meeting' else meeting)
    versions=[other,target] if snapshot_status=='current' else [target,other]
    task,ids=await add_task(p,org,versions)
    history_id=ids[-1] if snapshot_status=='current' else ids[0]
    async with p.pool.connection() as connection:
        row=(await function(load('tasks'),'load_task_histories')(connection,[history_id]))[0]
        text=function(load('chunking'),'render_task_snapshot')(row)
        chunks=await function(load('chunks'),'save_task_chunks')(connection,history_id,[prepared(text)])
    selected=[hit(chunks[0]['chunk_id'],task=task,parent=history_id,start_index=0,end_index=len(text),chunk_ids=[chunks[0]['chunk_id']])]
    passages=await function(load('chunks'),'load_chunk_passages')(p.pool,selected,tmp_path,ZoneInfo('UTC'))
    assert len(passages)==1
    result=passages[0]
    assert result['Task ID']==task and result['Task history/snapshot ID']==history_id
    assert result['Task completion status']==status and result['Snapshot status']==snapshot_status
    assert result['Assignee user IDs']==assignees and result['Task visibility']=='executives'
    assert result['Produced by']==produced_by
    assert result['Source meeting ID']==(meeting if produced_by=='meeting' else None)
    assert result['Editor user ID']==(None if produced_by=='meeting' else p.user)
    assert result['Source start index']==0 and result['Source end index']==len(text)
    assert set(result)=={'Source type','Passage text','Organization ID','Organization name','Source start index','Source end index',
                         'Task ID','Task history/snapshot ID','Task name','Task completion status','Task due date','Snapshot status',
                         'Snapshot recorded at','Assignee user IDs','Task visibility','Produced by','Source meeting ID','Editor user ID'}
    assert 'Task due date' in result
    if due_date is None:assert result['Task due date'] is None
    else:assert str(result['Task due date'])==due_date.isoformat()
    assert not {'chunk_id','chunk_ids'} & result.keys()


@pytest.mark.parametrize('populated',[False,True])
@pytest.mark.parametrize('summary_status',['pending','ready','error'])
@pytest.mark.parametrize('visibility',['all','executives'])
async def test_native_meeting_passage_returns_complete_model_field_mapping(postgres,tmp_path,populated,summary_status,visibility):
    p=postgres;org=await create_organization(p);zone=ZoneInfo('America/Detroit')
    registered=datetime(2026,1,1,2,30,tzinfo=UTC)
    scheduled=datetime(2026,1,5,15,tzinfo=UTC)
    actual=datetime(2026,1,5,15,3,tzinfo=UTC) if populated else None
    fields=dict(meeting_title='Skeletal Product Meeting',meeting_visibility=visibility,
                scheduled_time=scheduled,actual_time=actual,transcript_status='ready',summary_status=summary_status,
                meeting_zoom_uuid='synthetic-zoom-uuid' if populated else None,
                zoom_occurrence_id='synthetic-occurrence-id' if populated else None,
                meeting_zoom_link='https://example.invalid/meeting/source')
    meeting=await add_meeting(p,org,**fields)
    heading='Discussion' if populated else None;subheading='Testing assignments' if populated else None
    prefix='## Discussion\n### Testing assignments\n' if populated else ''
    body='世界 testing assignments.\n';raw=(prefix+body).encode()
    (tmp_path/f'{meeting}.md').write_bytes(raw)
    start=len(prefix.encode())
    async with p.pool.connection() as connection:
        await connection.execute('UPDATE meetings SET meeting_registered_time=%s WHERE meeting_id=%s',(registered,meeting))
        organization=await load('utils.db.organizations').get_organization(connection,org)
        source=await load('utils.db.meetings').load_meeting_row(connection,meeting)
        chunks=await function(load('chunks'),'save_meeting_chunks')(connection,meeting,[
            dict(start_index=start,end_index=len(raw),text=body,heading=heading,subheading=subheading,embedding=vector())])
    selected=[hit(chunks[0]['chunk_id'],source='meeting',parent=meeting,start_index=start,end_index=len(raw),
                  heading=heading,subheading=subheading,chunk_ids=[chunks[0]['chunk_id']])]
    result=(await function(load('chunks'),'load_chunk_passages')(p.pool,selected,tmp_path,zone))[0]
    assert set(result)=={'Source type','Passage text','Organization ID','Organization name',
                         'Meeting ID','Meeting title','Meeting visibility','Scheduled meeting time','Actual meeting time',
                         'Meeting registered at','Registered by user ID','Zoom meeting UUID','Zoom meeting number',
                         'Zoom occurrence ID','Zoom meeting link','Zoom summary processing status','Summary/task extraction processing status','Section heading','Subsection heading'}
    assert result['Source type']=='meeting' and result['Passage text']==body
    assert not {'start_index','end_index','Source start index','Source end index'} & result.keys()
    assert result['Organization ID']==org and result['Organization name']==organization['org_name']
    assert result['Section heading']==heading and result['Subsection heading']==subheading
    assert result['Registered by user ID']==p.user
    for name,label in [('meeting_id','Meeting ID'),('meeting_title','Meeting title'),
                       ('meeting_visibility','Meeting visibility'),('meeting_zoom_uuid','Zoom meeting UUID'),
                       ('meeting_zoom_number','Zoom meeting number'),('zoom_occurrence_id','Zoom occurrence ID'),
                       ('meeting_zoom_link','Zoom meeting link'),('transcript_status','Zoom summary processing status'),
                       ('summary_status','Summary/task extraction processing status')]:
        assert result[label]==source[name]
    for name,value in [('Scheduled meeting time',scheduled),('Actual meeting time',actual),('Meeting registered at',registered)]:
        if value is None:assert result[name] is None
        else:assert datetime.fromisoformat(str(result[name])).isoformat()==value.astimezone(zone).isoformat()


async def test_native_passage_loading_does_not_recheck_candidate_access(postgres,tmp_path):
    p=postgres;org=await create_organization(p);task,ids,chunks=await chunked_task(p,org,[dict(overview='available source')])
    # Access is intentionally absent from this API: candidate search owns that policy.
    selected=[hit(chunks[0]['chunk_id'],task=task,parent=ids[0],start_index=0,end_index=len('Overview:'),chunk_ids=[chunks[0]['chunk_id']])]
    assert await function(load('chunks'),'load_chunk_passages')(p.pool,selected,tmp_path,ZoneInfo('UTC'))
    assert await load('chunks').load_chunk_passages(p.pool,[],tmp_path,ZoneInfo('UTC'))==[]


async def test_native_meeting_creation_filter_uses_registration_not_occurrence(postgres):
    p=postgres;org=await create_organization(p)
    meeting=await add_meeting(p,org,transcript_status='ready',actual_time=datetime(2030,1,1,tzinfo=UTC))
    async with p.pool.connection() as connection:
        await connection.execute('UPDATE meetings SET meeting_registered_time=%s WHERE meeting_id=%s',(datetime(2026,1,1,2,tzinfo=UTC),meeting))
        await function(load('chunks'),'save_meeting_chunks')(connection,meeting,[prepared()])
        scope=await function(load('retrieval'),'load_search_scope')(connection,p.user)
    rows=await function(load('retrieval'),'semantic_search_chunks')(p.pool,scope,vector(),
        creation_start_date=date(2025,12,31),creation_end_date=date(2025,12,31),caller_timezone=ZoneInfo('America/Detroit'))
    assert len(rows)==1 and rows[0]['parent_id']==meeting


@pytest.mark.parametrize('filters,expected',[
    ({},{'task','meeting'}),({'assignee_ids':[]},{'task','meeting'}),
    ({'assignee_ids':[8]},{'task'}),({'due_start_date':date(2026,1,1)},{'task'}),
])
async def test_native_task_only_filters_exclude_meetings_but_empty_list_does_not(postgres,filters,expected):
    p=postgres;org=await create_organization(p)
    await chunked_task(p,org,[dict(assignees=[8],due_date=date(2026,2,1))])
    meeting=await add_meeting(p,org,transcript_status='ready')
    async with p.pool.connection() as connection:
        await function(load('chunks'),'save_meeting_chunks')(connection,meeting,[prepared()])
        scope=await function(load('retrieval'),'load_search_scope')(connection,p.user)
    rows=await function(load('retrieval'),'semantic_search_chunks')(p.pool,scope,vector(),caller_timezone=ZoneInfo('UTC'),**filters)
    assert {row['source_type'] for row in rows}==expected


@pytest.mark.parametrize('route',['tasks/create','tasks/overview'])
async def test_native_source_api_stays_successful_after_embedding_failure(postgres,tmp_path,monkeypatch,route):
    from unittest.mock import AsyncMock
    from information_support import patch_dependency, response
    from session_support import session_headers
    from support import asgi_call
    p=postgres;org=await create_organization(p);main=load('main');indexing=load('indexing')
    from rag_support import resources
    monkeypatch.setattr(main.app.state,'pool',p.pool,raising=False)
    monkeypatch.setattr(main.app.state,'search',resources(session=object(),tokenizer=tokenizer()),raising=False)
    failure=AsyncMock(side_effect=RuntimeError('synthetic unavailable embedding'))
    patch_dependency(monkeypatch,indexing,'prepare_task_chunks',failure)
    if route=='tasks/create':args=dict(org_id=org,task_name='Persisted despite embedding failure')
    else:
        task,_=await add_task(p,org,[{}]);args=dict(org_id=org,task_id=task,overview='Persisted changed overview')
    frames=await asgi_call(main.app,dict(user_id=p.user,args=args),path='/'+route,headers=await session_headers(p.pool,p.user))
    status,body=response(frames)
    assert status==(201 if route=='tasks/create' else 204)
    if route=='tasks/create':task=body['task_id']
    async with p.pool.connection() as connection:
        history=await load('tasks').load_one_task_full_history(connection,task)
        count=await (await connection.execute('SELECT count(*) AS count FROM task_chunks WHERE task_history_id=%s',(history[0]['task_history_id'],))).fetchone()
    assert history and count['count']==0 and failure.await_count==1



async def test_native_role_change_rechecks_passages_and_hides_private_source_meeting(postgres, org_api):
    from utils.search.retrieval import merge_passage_ranges

    org = await org_api.register()
    guest = await org_api.join(org)
    role = await org_api.role(org, 'private')
    meeting = await add_meeting(postgres, org, transcript_status='ready', meeting_visibility=[role])
    _, _, chunks = await chunked_task(postgres, org, [
        dict(meeting_id=meeting, task_visibility=[role]),
        dict(task_visibility=None),
    ])
    selected = merge_passage_ranges(chunks[:1])
    load_passages = load('chunks').load_chunk_passages

    async def passages(user_id):
        return await load_passages(postgres.pool, selected, None, ZoneInfo('UTC'), user_id=user_id)

    result, = await passages(guest)
    assert result['Source meeting ID'] is None
    result, = await passages(postgres.user)
    assert result['Source meeting ID'] == meeting
    assert await org_api.call('organizations/roles/delete',
                              dict(org_id=org, role_id=role, replacement_role_id=1)) == (204, None)
    result, = await passages(guest)
    assert result['Task visibility'] == []
    assert result['Source meeting ID'] is None
    task_id = chunks[0]['task_id']
    assert await org_api.call('tasks/visibility',
                              dict(org_id=org, task_id=task_id, task_visibility=[1])) == (204, None)
    assert await passages(guest) == []
