"""Search composition: filter propagation, independent failure, bounded candidates, and late passage loading."""
import asyncio
from copy import deepcopy
from datetime import date
from unittest.mock import AsyncMock, Mock
from zoneinfo import ZoneInfo

import pytest

from information_support import patch_dependency
from rag_support import Transactions, function, hit, identity, load, resources, tokenizer, vector

pytestmark=pytest.mark.rag


@pytest.fixture
def search(monkeypatch):
    module=load('retrieval');pool=Transactions();shared=resources(session=object(),tokenizer=tokenizer(),index=object())
    spies={
        'embed_texts':AsyncMock(return_value=[vector()]),
        'keyword_search_chunks':AsyncMock(return_value=[hit(1)]),
        'semantic_search_chunks':AsyncMock(return_value=[hit(2,source='meeting',parent=31)]),
        'load_chunk_passages':AsyncMock(return_value=[{'Source type':'task','Task ID':21,'Task history/snapshot ID':101,'Passage text':'passage'}]),
    }
    async def current_chunks(connection, user_id, keys):
        assert user_id==7
        return [dict(hit(chunk_id,parent=parent_id),source_type=source_type)
                for source_type,parent_id,chunk_id in keys]
    spies['load_chunks']=AsyncMock(side_effect=current_chunks)
    for name,spy in spies.items():patch_dependency(monkeypatch,module,name,spy)
    return module,pool,shared,spies


@pytest.mark.parametrize('keyword,semantic',[('ok','ok'),('empty','ok'),('ok','empty'),('empty','empty'),
                                           ('error','ok'),('ok','error'),('error','error')])
async def test_search_uses_working_leg_and_empty_list_for_no_candidates(search,keyword,semantic):
    module,pool,shared,spies=search
    for name,mode in [('keyword_search_chunks',keyword),('semantic_search_chunks',semantic)]:
        if mode=='empty':spies[name].return_value=[]
        if mode=='error':spies[name].side_effect=RuntimeError('synthetic search failure')
    output=await function(module,'search_chunks')(pool,shared,7,'query',caller_timezone=ZoneInfo('UTC'))
    assert isinstance(output,list)
    if keyword!='ok' and semantic!='ok':
        assert output==[];spies['load_chunk_passages'].assert_not_called()
    else:
        assert output and spies['load_chunk_passages'].await_count==1
    assert spies['keyword_search_chunks'].await_count==1 and spies['semantic_search_chunks'].await_count==1


async def test_keyword_only_without_query_embedding_skips_mmr(search,monkeypatch):
    module,pool,shared,spies=search
    spies['embed_texts'].side_effect=RuntimeError('synthetic encoder unavailable')
    selected=Mock(side_effect=AssertionError('MMR cannot run without a query vector'))
    patch_dependency(monkeypatch,module,'select_mmr_chunks',selected)
    await function(module,'search_chunks')(pool,shared,7,'query',caller_timezone=ZoneInfo('UTC'))
    assert spies['keyword_search_chunks'].await_count==1
    selected.assert_not_called()


async def test_semantic_database_failure_still_uses_mmr_with_keyword_vectors(search,monkeypatch):
    module,pool,shared,spies=search
    spies['semantic_search_chunks'].side_effect=RuntimeError('synthetic vector SQL')
    selected=Mock(return_value=[hit(1)])
    patch_dependency(monkeypatch,module,'select_mmr_chunks',selected)
    await function(module,'search_chunks')(pool,shared,7,'query',caller_timezone=ZoneInfo('UTC'))
    assert selected.call_count==1


@pytest.mark.parametrize('cancelled',['keyword_search_chunks','semantic_search_chunks','embed_texts','load_chunk_passages'])
async def test_search_cancellation_is_not_disguised_as_empty_results(search,cancelled):
    module,pool,shared,spies=search
    spies[cancelled].side_effect=asyncio.CancelledError()
    with pytest.raises(asyncio.CancelledError):
        await function(module,'search_chunks')(pool,shared,7,'query',caller_timezone=ZoneInfo('UTC'))


async def test_all_optional_filters_and_bound_timezone_reach_both_searches(search):
    module,pool,shared,spies=search
    filters=dict(org_id=11,creation_start_date=date(2026,3,7),creation_end_date=date(2026,3,9),
                 due_start_date=date(2026,4,1),due_end_date=date(2026,4,30),assignee_ids=[8,9],
                 caller_timezone=ZoneInfo('America/Detroit'))
    before=deepcopy(filters)
    await function(module,'search_chunks')(pool,shared,7,'query',**filters)
    for name in ['keyword_search_chunks','semantic_search_chunks']:
        call=spies[name].await_args
        for key,value in filters.items():assert call.kwargs[key]==value
    assert filters==before


@pytest.mark.parametrize('query',['',' \n\t',' '.join(['word']*511)])
async def test_invalid_or_oversized_search_has_no_partial_silent_truncation(search,query):
    module,pool,shared,spies=search
    output=await function(module,'search_chunks')(pool,shared,7,query,caller_timezone=ZoneInfo('UTC'))
    assert output==[]
    spies['keyword_search_chunks'].assert_not_called()
    spies['semantic_search_chunks'].assert_not_called()


@pytest.mark.parametrize('filters',[
    dict(creation_start_date=date(2026,2,2),creation_end_date=date(2026,2,1)),
    dict(due_start_date=date(2026,2,2),due_end_date=date(2026,2,1)),
])
async def test_reversed_ranges_return_empty_without_running_searches(search,filters):
    module,pool,shared,spies=search
    assert await function(module,'search_chunks')(pool,shared,7,'query',caller_timezone=ZoneInfo('UTC'),**filters)==[]
    spies['keyword_search_chunks'].assert_not_called();spies['semantic_search_chunks'].assert_not_called()


async def test_only_mmr_selected_chunks_load_source_text(search,monkeypatch):
    module,pool,shared,spies=search
    rows=[hit(i,parent=100+i,task=i) for i in range(1,31)]
    spies['keyword_search_chunks'].return_value=rows
    spies['semantic_search_chunks'].return_value=[]
    chosen=[rows[4],rows[9]]
    patch_dependency(monkeypatch,module,'select_mmr_chunks',Mock(return_value=chosen))
    await function(module,'search_chunks')(pool,shared,7,'query',caller_timezone=ZoneInfo('UTC'))
    descriptors=spies['load_chunk_passages'].await_args.args[1]
    assert {row['parent_id'] for row in descriptors}=={105,110}
    assert all('user_id' not in row for row in descriptors)
    assert spies['load_chunk_passages'].await_args.kwargs['user_id']==7


async def test_keyword_history_limit_keeps_later_task_within_initial_cap(monkeypatch):
    module=load('retrieval');pool=Transactions()
    rows=[hit(i,parent=100+i,task=21) for i in range(1,100)]+[hit(100,parent=500,task=22)]
    raw=[{key:row[key] for key in ['source_type','parent_id','chunk_id','score']} for row in rows]
    patch_dependency(monkeypatch,module,'load_visible_chunk_keys',AsyncMock(return_value=[identity(row) for row in rows]))
    query=Mock(return_value=raw);patch_dependency(monkeypatch,module,'search_keyword_chunks',query)
    patch_dependency(monkeypatch,module,'load_chunks',AsyncMock(return_value=rows))
    result=await function(module,'keyword_search_chunks')(pool,object(),7,'query',caller_timezone=ZoneInfo('UTC'))
    assert [row['chunk_id'] for row in result]==[1,2,3,100]
    assert query.call_count==1


@pytest.mark.parametrize('failed',['load_visible_chunk_keys','search_keyword_chunks','load_chunks'])
async def test_keyword_candidate_failures_become_empty(monkeypatch,failed):
    module=load('retrieval');pool=Transactions()
    for name,value in [('load_visible_chunk_keys',[('task',101,1)]),('search_keyword_chunks',[hit()]),('load_chunks',[hit()])]:
        spy=Mock(return_value=value) if name=='search_keyword_chunks' else AsyncMock(return_value=value)
        if name==failed:spy.side_effect=RuntimeError('synthetic keyword dependency')
        patch_dependency(monkeypatch,module,name,spy)
    assert await function(module,'keyword_search_chunks')(pool,object(),7,'query',caller_timezone=ZoneInfo('UTC'))==[]


async def test_final_recheck_drops_revoked_candidates(search):
    module,pool,shared,spies=search
    spies['load_chunks'].side_effect=None
    spies['load_chunks'].return_value=[]
    assert await function(module,'search_chunks')(pool,shared,7,'query',caller_timezone=ZoneInfo('UTC'))==[]


async def test_semantic_query_failure_returns_empty():
    from support import Database
    db=Database(fail='execute',error=RuntimeError('synthetic vector SQL'))
    assert await function(load('retrieval'),'semantic_search_chunks')(
        db,7,vector(),caller_timezone=ZoneInfo('UTC'))==[]


async def test_combined_pool_reapplies_three_history_limit_after_fusion(search,monkeypatch):
    module,pool,shared,spies=search
    spies['keyword_search_chunks'].return_value=[hit(i,parent=100+i,rank=i) for i in [1,2,3]]
    spies['semantic_search_chunks'].return_value=[hit(i,parent=100+i,rank=i-3) for i in [4,5]]
    selected=Mock(side_effect=lambda rows,*args,**kwargs:list(rows))
    patch_dependency(monkeypatch,module,'select_mmr_chunks',selected)
    await function(module,'search_chunks')(pool,shared,7,'query',caller_timezone=ZoneInfo('UTC'))
    assert [row['task_history_id'] for row in selected.call_args.args[0]]==[101,104,102]


@pytest.mark.parametrize('embedding_available',[True,False])
async def test_final_selection_is_at_most_ten_before_loading_passages(search,embedding_available):
    module,pool,shared,spies=search
    spies['keyword_search_chunks'].return_value=[hit(i,parent=100+i,task=i,rank=i) for i in range(1,31)]
    spies['semantic_search_chunks'].return_value=[]
    if not embedding_available:spies['embed_texts'].side_effect=RuntimeError('synthetic unavailable model')
    await function(module,'search_chunks')(pool,shared,7,'query',caller_timezone=ZoneInfo('UTC'))
    assert len(spies['load_chunk_passages'].await_args.args[1])==10


async def test_510_content_token_query_is_accepted_without_prefix(search):
    module,pool,shared,spies=search;query=' '.join(['word']*510)
    await function(module,'search_chunks')(pool,shared,7,query,caller_timezone=ZoneInfo('UTC'))
    assert spies['embed_texts'].await_args.args[1]==[query]
    assert spies['keyword_search_chunks'].await_count==1


async def test_final_access_check_failure_returns_empty_instead_of_terminating_tool(search):
    module,pool,shared,spies=search
    spies['load_chunks'].side_effect=RuntimeError('synthetic membership query failure')
    assert await function(module,'search_chunks')(pool,shared,7,'query',caller_timezone=ZoneInfo('UTC'))==[]


async def test_independent_candidate_legs_can_make_progress_concurrently(search):
    module,pool,shared,spies=search;keyword_started=asyncio.Event();semantic_started=asyncio.Event()
    async def keyword(*args,**kwargs):
        keyword_started.set();await semantic_started.wait();return [hit(1)]
    async def semantic(*args,**kwargs):
        semantic_started.set();await keyword_started.wait();return [hit(2,source='meeting',parent=31)]
    spies['keyword_search_chunks'].side_effect=keyword
    spies['semantic_search_chunks'].side_effect=semantic
    async with asyncio.timeout(2):
        assert await function(module,'search_chunks')(pool,shared,7,'query',caller_timezone=ZoneInfo('UTC'))
