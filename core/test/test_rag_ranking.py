"""Ranking contracts use real implementation functions and explicit mathematical cases."""
from copy import deepcopy
from itertools import permutations

import pytest

from rag_support import function, hit, identity, load, vector

pytestmark = pytest.mark.rag


@pytest.mark.parametrize('keyword,semantic,expected', [
    ([], [], {}), ([hit()], [], {('task',101,1):1/61}),
    ([], [hit(source='meeting',parent=31)], {('meeting',31,1):1/61}),
    ([hit()], [hit()], {('task',101,1):2/61}),
    ([hit(),hit(2)], [hit(2),hit(3)],
     {('task',101,1):1/61, ('task',101,2):1/62+1/61, ('task',101,3):1/62}),
])
def test_rrf_missing_ranks_union_and_equal_weights(keyword, semantic, expected):
    for rows in [keyword,semantic]:
        for rank,row in enumerate(rows,1):row['rank']=rank
    before=deepcopy((keyword,semantic))
    result=function(load('retrieval'),'reciprocal_rank_fusion')(keyword,semantic,60)
    assert len(result)==len(expected)
    assert {identity(row) for row in result}==set(expected)
    assert [row['rrf_score'] for row in result]==sorted((row['rrf_score'] for row in result),reverse=True)
    for row in result:assert row['rrf_score']==pytest.approx(expected[identity(row)])
    assert (keyword,semantic)==before


def test_rrf_dedup_uses_source_parent_and_chunk_not_text_or_chunk_alone():
    rows=[hit(1,parent=101),hit(1,parent=102),hit(1,source='meeting',parent=101)]
    result=function(load('retrieval'),'reciprocal_rank_fusion')(rows,list(reversed(rows)),60)
    assert len(result)==3 and {identity(row) for row in result}=={identity(row) for row in rows}


def test_rrf_ties_are_meeting_first_then_ascending_chunk_id():
    result=function(load('retrieval'),'reciprocal_rank_fusion')(
        [hit(5)], [hit(8,source='meeting',parent=31)],60)
    assert [row['source_type'] for row in result]==['meeting','task']


@pytest.mark.parametrize('limit',[0,1,3,10])
def test_mmr_empty_and_count_limits(limit):
    select=function(load('retrieval'),'select_mmr_chunks')
    assert select([],vector(),limit,.5)==[]
    rows=[hit(i,embedding=vector(i)) for i in range(4)]
    result=select(rows,vector(),limit,.5)
    assert len(result)==min(limit,4) and len({identity(row) for row in result})==len(result)


def test_mmr_uses_cosine_not_rrf_and_does_not_mutate_inputs():
    rows=[hit(1,embedding=vector(1),rrf_score=100),hit(2,embedding=vector(),rrf_score=.001)]
    before=deepcopy(rows)
    assert function(load('retrieval'),'select_mmr_chunks')(rows,vector(),1,.5)[0]['chunk_id']==2
    assert rows==before


def test_mmr_diversity_beats_duplicate_at_equal_weight():
    query=vector();first=vector(1);different=vector(2)
    first[0]=.8;first[1]=.6
    different[0]=.8;different[2]=.6
    rows=[hit(1,embedding=first,rrf_score=3),hit(2,embedding=first,rrf_score=2),hit(3,embedding=different,rrf_score=1)]
    result=function(load('retrieval'),'select_mmr_chunks')(rows,query,2,.5)
    assert [row['chunk_id'] for row in result]==[1,3]


def test_mmr_cosine_is_invariant_to_vector_length_and_keeps_weak_matches():
    rows=[hit(1,embedding=[x*10 for x in vector()]),hit(2,embedding=vector(0,-1)),hit(3,embedding=vector(1))]
    result=function(load('retrieval'),'select_mmr_chunks')(rows,[x*7 for x in vector()],10,.5)
    assert result[0]['chunk_id']==1 and len(result)==3


def test_mmr_negative_redundancy_is_zero_not_a_bonus():
    a=vector();opposite=vector(0,-1);orthogonal=vector(1)
    rows=[hit(1,embedding=a,rrf_score=3),hit(2,embedding=opposite,rrf_score=1),hit(3,embedding=orthogonal,rrf_score=2)]
    result=function(load('retrieval'),'select_mmr_chunks')(rows,vector(),2,0)
    assert [row['chunk_id'] for row in result]==[1,3]


def test_history_limit_counts_histories_not_chunks_and_keeps_later_chunks():
    rows=[hit(1,parent=101),hit(2,parent=102),hit(3,parent=103),hit(4,parent=104),
          hit(5,parent=101),hit(6,parent=201,task=22),hit(7,source='meeting',parent=31)]
    before=deepcopy(rows)
    result=function(load('retrieval'),'limit_task_histories')(iter(rows),3,30)
    assert [row['chunk_id'] for row in result]==[1,2,3,5,6,7] and rows==before


@pytest.mark.parametrize('history_limit,candidate_limit,expected',[(3,0,0),(3,2,2),(1,30,1),(3,None,3)])
def test_history_and_output_limits(history_limit,candidate_limit,expected):
    rows=[hit(i,parent=100+i) for i in range(1,5)]
    limiter=function(load('retrieval'),'limit_task_histories')
    assert limiter([],history_limit,candidate_limit)==[]
    result=limiter(iter(rows),history_limit,candidate_limit)
    assert len(result)==expected


def test_history_limiter_stops_consuming_after_output_limit():
    def bounded():
        yield hit(1)
        yield hit(2)
        raise AssertionError('Consumed beyond the retained candidate limit')
    assert len(function(load('retrieval'),'limit_task_histories')(bounded(),3,2))==2


def test_history_limit_does_not_group_by_parent_id_alone():
    rows=[hit(i,parent=101+i,task=21) for i in range(3)]
    rows += [hit(9,parent=900,task=22),hit(10,source='meeting',parent=101)]
    result=function(load('retrieval'),'limit_task_histories')(rows,3,None)
    assert len(result)==5


@pytest.mark.parametrize('source,parent,heading', [('task',101,None),('meeting',31,'Repeated')])
def test_merge_overlap_uses_exact_union_and_preserves_chunk_ids(source,parent,heading):
    rows=[hit(1,source=source,parent=parent,start_index=0,end_index=10,heading=heading),
          hit(2,source=source,parent=parent,start_index=6,end_index=15,heading=heading)]
    before=deepcopy(rows)
    result=function(load('retrieval'),'merge_passage_ranges')(rows)
    assert len(result)==1 and (result[0]['start_index'],result[0]['end_index'])==(0,15)
    assert set(result[0]['chunk_ids'])=={1,2} and rows==before


@pytest.mark.parametrize('case',['empty','disjoint','touching','different-history','different-source','repeated-heading'])
def test_merge_does_not_join_unrelated_bodies(case):
    rows=[hit(1,source='meeting',parent=31,start_index=0,end_index=10,heading='Same'),
          hit(2,source='meeting',parent=31,start_index=20,end_index=30,heading='Same')]
    if case=='empty':rows=[]
    if case=='touching':rows[1].update(start_index=10,end_index=20)
    if case=='different-history':rows=[hit(1,parent=101),hit(2,parent=102)]
    if case=='different-source':rows=[hit(1,parent=31),hit(2,source='meeting',parent=31)]
    result=function(load('retrieval'),'merge_passage_ranges')(rows)
    assert len(result)==len(rows)


@pytest.mark.parametrize('ranges',list(permutations([(0,10),(7,20),(18,30)])))
def test_merge_transitive_overlap_is_independent_of_selection_order(ranges):
    rows=[hit(i,start_index=start,end_index=end) for i,(start,end) in enumerate(ranges,1)]
    result=function(load('retrieval'),'merge_passage_ranges')(rows)
    assert len(result)==1 and (result[0]['start_index'],result[0]['end_index'])==(0,30)
    assert set(result[0]['chunk_ids'])=={1,2,3}


def test_merge_contained_range_keeps_outer_end_and_both_identities():
    rows=[hit(1,start_index=0,end_index=30),hit(2,start_index=10,end_index=15)]
    result=function(load('retrieval'),'merge_passage_ranges')(rows)
    assert len(result)==1 and (result[0]['start_index'],result[0]['end_index'])==(0,30)
    assert set(result[0]['chunk_ids'])=={1,2}


def test_rrf_rank_constant_and_same_type_tie_order():
    result=function(load('retrieval'),'reciprocal_rank_fusion')([hit(9)],[hit(2,parent=102)],10)
    assert [row['chunk_id'] for row in result]==[2,9]
    assert all(row['rrf_score']==pytest.approx(1/11) for row in result)
