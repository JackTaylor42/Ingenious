"""Atomic per-source storage, generated identifiers, post-commit publication, and failure isolation."""
import asyncio
from copy import deepcopy
from unittest.mock import AsyncMock, Mock

import pytest

from information_support import patch_dependency, snapshot
from rag_support import Transactions, function, load, prepared, resources, tokenizer, vector

pytestmark=pytest.mark.rag


def documents(call):
    if 'documents' in call.kwargs:return call.kwargs['documents']
    return next(value for value in call.args if isinstance(value,list) and value and isinstance(value[0],dict) and 'chunk_id' in value[0])


@pytest.mark.parametrize('source',['task','meeting'])
async def test_prepare_completes_all_embeddings_without_allocating_ids(source,monkeypatch):
    module=load('indexing');rows=[dict(start_index=0,end_index=4,text='text'),dict(start_index=1,end_index=5,text='ext!')]
    chunker=Mock(return_value=rows)
    patch_dependency(monkeypatch,module,'chunk_task_snapshot' if source=='task' else 'chunk_meeting_summary',chunker)
    embed=AsyncMock(return_value=[vector(),vector(1)])
    patch_dependency(monkeypatch,module,'embed_texts',embed)
    before=deepcopy(rows);shared=resources(session=object(),tokenizer=tokenizer())
    args=(snapshot(),shared) if source=='task' else ('## Meeting\ntext','Meeting',shared)
    output=await function(module,'prepare_task_chunks' if source=='task' else 'prepare_meeting_chunks')(*args)
    assert [r['embedding'] for r in output]==[vector(),vector(1)]
    assert [r['text'] for r in output]==['text','ext!'] and rows==before
    assert all('chunk_id' not in row for row in output)
    embed.assert_awaited_once()
    prefix='Task name: Task' if source=='task' else 'Meeting title: Meeting'
    assert embed.await_args.args[1]==[prefix+'\n\ntext',prefix+'\n\next!']
    assert [r['search_text'] for r in output]==embed.await_args.args[1]


@pytest.mark.parametrize('source',['task','meeting'])
async def test_prepare_embedding_failure_does_not_return_partial_chunks(source,monkeypatch):
    module=load('indexing')
    patch_dependency(monkeypatch,module,'chunk_task_snapshot' if source=='task' else 'chunk_meeting_summary',Mock(return_value=[dict(start_index=0,end_index=4,text='text')]))
    patch_dependency(monkeypatch,module,'embed_texts',AsyncMock(side_effect=RuntimeError('synthetic embedding failure')))
    with pytest.raises(RuntimeError):
        shared=resources(session=object(),tokenizer=tokenizer())
        args=(snapshot(),shared) if source=='task' else ('text','Meeting',shared)
        await function(module,'prepare_task_chunks' if source=='task' else 'prepare_meeting_chunks')(*args)


@pytest.mark.parametrize('source',['task','meeting'])
async def test_title_shares_embedding_budget_without_changing_source_text(source,monkeypatch):
    module=load('indexing');body=' '.join(['word']*500)
    embed=AsyncMock(side_effect=lambda resources,texts:[vector() for _ in texts])
    patch_dependency(monkeypatch,module,'embed_texts',embed)
    shared=resources(session=object(),tokenizer=tokenizer())
    chunks=await (module.prepare_task_chunks(snapshot(task_name='Distinct Task Title',overview=body),shared)
                  if source=='task' else module.prepare_meeting_chunks('## Topic\n'+body,'Distinct Meeting Title',shared))
    assert len(chunks)>1
    assert all(module.count_tokens(shared['tokenizer'],chunk['search_text'])<=500 for chunk in chunks)
    assert all('Distinct' not in chunk['text'] and 'Distinct' in chunk['search_text'] for chunk in chunks)
    assert embed.await_args.args[1]==[chunk['search_text'] for chunk in chunks]


@pytest.fixture
def indexer(monkeypatch):
    module=load('indexing');pool=Transactions();shared=resources(session=object(),tokenizer=tokenizer())
    rows=[snapshot(task_history_id=i) for i in [101,102,103]]
    patch_dependency(monkeypatch,module,'load_task_histories',AsyncMock(return_value=rows))
    prepare=AsyncMock(return_value=[prepared()|dict(search_text='Task name: Task\n\npassage')]);patch_dependency(monkeypatch,module,'prepare_task_chunks',prepare)
    saved=[]
    async def save(connection,history_id,parts):
        saved.append((connection,history_id,deepcopy(parts)))
        return [dict(chunk_id=1000+history_id,start_index=r['start_index'],end_index=r['end_index']) for r in parts]
    patch_dependency(monkeypatch,module,'save_task_chunks',save)
    publish=AsyncMock();patch_dependency(monkeypatch,module,'publish_keyword_changes',publish)
    return module,pool,shared,prepare,saved,publish


async def test_task_indexing_uses_ids_returned_by_postgres_and_publishes_after_commit(indexer):
    module,pool,shared,prepare,saved,publish=indexer
    await function(module,'embed_index_task_history')(pool,shared,[101,102,103,101])
    assert [value[1] for value in saved]==[101,102,103]
    assert prepare.await_count==3 and publish.await_count==3
    for save,call in zip(saved,publish.await_args_list):
        assert ('commit',save[0]) in pool.events
        assert [row['chunk_id'] for row in documents(call)]==[1000+save[1]]
        assert documents(call)[0]['text']=='Task name: Task\n\npassage'


@pytest.mark.parametrize('phase',['prepare','save','commit','keyword'])
async def test_task_index_failure_is_nonfatal_and_later_sources_continue(indexer,monkeypatch,phase):
    module,pool,shared,prepare,saved,publish=indexer
    if phase=='prepare':prepare.side_effect=[[prepared()|dict(search_text='Task name: Task\n\npassage')],
                             RuntimeError('synthetic preparation'),
                             [prepared()|dict(search_text='Task name: Task\n\npassage')]]
    elif phase=='save':
        async def save(connection,history_id,parts):
            if history_id==102:raise RuntimeError('synthetic chunk write')
            saved.append((connection,history_id,deepcopy(parts)))
            return [dict(chunk_id=1000+history_id,start_index=r['start_index'],end_index=r['end_index']) for r in parts]
        patch_dependency(monkeypatch,module,'save_task_chunks',save)
    elif phase=='commit':pool.fail_commit=lambda connection:any(item[0] is connection for item in saved)
    else:publish.side_effect=RuntimeError('synthetic keyword failure')
    await function(module,'embed_index_task_history')(pool,shared,[101,102,103])
    assert prepare.await_count==3
    if phase=='commit':assert publish.await_count==0
    elif phase in {'prepare','save'}:assert publish.await_count==2


async def test_cancelled_snapshot_stops_remaining_work(indexer):
    module,pool,shared,prepare,saved,publish=indexer
    prepare.side_effect=asyncio.CancelledError()
    with pytest.raises(asyncio.CancelledError):
        await function(module,'embed_index_task_history')(pool,shared,[101,102,103])
    assert prepare.await_count==1 and saved==[] and not publish.await_count


async def test_empty_or_deleted_history_ids_do_not_prepare_or_publish(indexer,monkeypatch):
    module,pool,shared,prepare,saved,publish=indexer
    patch_dependency(monkeypatch,module,'load_task_histories',AsyncMock(return_value=[]))
    await function(module,'embed_index_task_history')(pool,shared,[])
    await module.embed_index_task_history(pool,shared,[999])
    assert not prepare.await_count and not publish.await_count and saved==[]


@pytest.mark.parametrize('failure',[None,'prepare','save','keyword'])
async def test_meeting_indexing_is_independent_of_source_readiness_and_nonfatal(monkeypatch,failure):
    module=load('indexing');pool=Transactions();shared=resources(session=object(),tokenizer=tokenizer())
    prepare=AsyncMock(return_value=[prepared()|dict(search_text='Meeting title: Meeting\n\npassage')])
    save=AsyncMock(return_value=[dict(chunk_id=500,start_index=0,end_index=7)])
    publish=AsyncMock()
    for name,spy in [('prepare_meeting_chunks',prepare),('save_meeting_chunks',save),('publish_keyword_changes',publish)]:patch_dependency(monkeypatch,module,name,spy)
    if failure: {'prepare':prepare,'save':save,'keyword':publish}[failure].side_effect=RuntimeError('synthetic indexing failure')
    status=AsyncMock();patch_dependency(monkeypatch,module,'set_zoom_transcript_status',status,required=False)
    await function(module,'embed_index_meeting_summary')(pool,shared,31,'## Heading\npassage','Meeting')
    status.assert_not_called()
    if failure=='prepare':save.assert_not_called();publish.assert_not_called()
    elif failure=='save':publish.assert_not_called()
    elif failure is None:
        assert ('commit',save.await_args.args[0]) in pool.events
        assert documents(publish.await_args)[0]['chunk_id']==500


@pytest.mark.parametrize('method',['delete','upsert','commit','reload'])
async def test_keyword_publication_failures_are_nonfatal_and_not_retried(monkeypatch,method):
    module=load('indexing');events=[]
    class Writer:
        def commit(self):
            events.append('commit')
            if method=='commit':raise RuntimeError('synthetic commit')
        def rollback(self):events.append('rollback')
    class Index:
        def reload(self):
            events.append('reload')
            if method=='reload':raise RuntimeError('synthetic reload')
    def delete(*args,**kwargs):
        events.append('delete')
        if method=='delete':raise RuntimeError('synthetic delete')
    def upsert(*args,**kwargs):
        events.append('upsert')
        if method=='upsert':raise RuntimeError('synthetic add')
    patch_dependency(monkeypatch,module,'delete_keyword_chunks',delete)
    patch_dependency(monkeypatch,module,'upsert_keyword_chunks',upsert)
    shared=resources(index=Index(),writer=Writer())
    await function(module,'publish_keyword_changes')(shared,[31],[101],[prepared()|dict(chunk_id=1,source_type='task',parent_id=101)])
    assert events.count(method if method!='upsert' else 'upsert')==1
    assert not shared['writer_lock'].locked()
    if method=='reload':assert 'rollback' not in events and events.index('commit')<events.index('reload')
    else:assert events.count('rollback')==1


async def test_indexing_errors_log_class_without_source_or_exception_text(indexer,caplog):
    module,pool,shared,prepare,saved,publish=indexer
    marker='synthetic-source-text-must-not-be-logged'
    prepare.side_effect=RuntimeError(marker)
    await function(module,'embed_index_task_history')(pool,shared,[101,102,103])
    assert caplog.records and marker not in caplog.text
    assert all(getattr(record,'error_type',None)=='RuntimeError' for record in caplog.records)
    assert saved==[] and not publish.await_count


async def test_cancelled_keyword_publication_holds_writer_until_native_batch_finishes(monkeypatch):
    from threading import Event
    module=load('indexing');entered=Event();release=Event();events=[]
    class Writer:
        def commit(self):
            entered.set();assert release.wait(2);events.append('commit')
        def rollback(self):events.append('rollback')
    class Index:
        def reload(self):events.append('reload')
    patch_dependency(monkeypatch,module,'delete_keyword_chunks',lambda *a,**k:events.append('delete'))
    patch_dependency(monkeypatch,module,'upsert_keyword_chunks',lambda *a,**k:events.append('upsert'))
    shared=resources(index=Index(),writer=Writer())
    task=asyncio.create_task(function(module,'publish_keyword_changes')(shared,[31],[],[prepared()|dict(chunk_id=1,source_type='meeting',parent_id=31)]))
    try:
        assert await asyncio.to_thread(entered.wait,2)
        task.cancel();await asyncio.sleep(0)
        assert not task.done() and shared['writer_lock'].locked()
        release.set()
        with pytest.raises(asyncio.CancelledError):await task
        assert events==['delete','upsert','commit','reload']
        assert not shared['writer_lock'].locked()
    finally:
        release.set()
        if not task.done():task.cancel()
        await asyncio.gather(task,return_exceptions=True)


async def test_keyword_publication_commits_once_with_lock_held_through_reload(monkeypatch):
    module=load('indexing');events=[];shared=resources()
    def record(name):
        assert shared['writer_lock'].locked()
        events.append(name)
    class Writer:
        def commit(self):record('commit')
        def rollback(self):raise AssertionError('Successful publication must not roll back')
    class Index:
        def reload(self):record('reload')
    shared.update(index=Index(),writer=Writer())
    patch_dependency(monkeypatch,module,'delete_keyword_chunks',lambda *args,**kwargs:record('delete'))
    patch_dependency(monkeypatch,module,'upsert_keyword_chunks',lambda *args,**kwargs:record('upsert'))
    await function(module,'publish_keyword_changes')(shared,[31],[],[prepared()|dict(chunk_id=1,source_type='meeting',parent_id=31)])
    assert events==['delete','upsert','commit','reload'] and not shared['writer_lock'].locked()
