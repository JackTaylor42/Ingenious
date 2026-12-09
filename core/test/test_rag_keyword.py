"""Native Tantivy integration: composite identities, filtering, replacement, and hit limits."""
from copy import deepcopy
from unittest.mock import Mock

import pytest

from rag_support import function, identity, load

pytestmark=[pytest.mark.rag,pytest.mark.integration]


@pytest.fixture
def keyword(tmp_path):
    pytest.importorskip('tantivy',reason='User-provisioned Tantivy required for native index contracts')
    module=load('keyword')
    handles=function(module,'open_keyword_index')(tmp_path/'keyword')
    yield module,handles
    writer=handles['writer']
    if hasattr(writer,'wait_merging_threads'):writer.wait_merging_threads()


def document(chunk_id,source='task',parent=101,text='release'):
    return dict(source_type=source,parent_id=parent,chunk_id=chunk_id,text=text)


def commit(handles):
    handles['writer'].commit();handles['index'].reload()


def search(module,handles,query,documents):
    return function(module,'search_keyword_chunks')(handles['index'],query,[identity(row) for row in documents],100)


def test_index_persists_identifiers_but_not_chunk_text(keyword):
    module,handles=keyword;docs=[document(1)]
    function(module,'upsert_keyword_chunks')(handles,docs);commit(handles)
    rows=search(module,handles,'release',docs)
    assert len(rows)==1 and identity(rows[0])==identity(docs[0]) and rows[0]['score']>0
    assert not {'text','body','embedding','start_index','end_index'} & rows[0].keys()
    index=handles['index'];reader=index.searcher()
    native=reader.search(index.parse_query('release',['body']),limit=1)
    stored=reader.doc(native.hits[0][1]).to_dict()
    assert 'body' not in stored and 'text' not in stored


def test_upsert_replaces_one_composite_identity_without_duplicate_hits(keyword):
    module,handles=keyword
    old=[document(1),document(1,source='meeting',parent=101),document(1,parent=102)]
    module.upsert_keyword_chunks(handles,old);commit(handles)
    module.upsert_keyword_chunks(handles,[document(1,text='replacement')]);commit(handles)
    assert {identity(row) for row in search(module,handles,'release',old)}=={identity(row) for row in old[1:]}
    assert [identity(row) for row in search(module,handles,'replacement',old)]==[identity(old[0])]


@pytest.mark.parametrize('source,individual',[('task',False),('task',True),('meeting',False),('meeting',True)])
def test_delete_by_source_and_optional_chunk_ids(keyword,source,individual):
    module,handles=keyword
    docs=[document(i,source=kind,parent=parent) for kind,parent in [('task',101),('task',102),('meeting',101)] for i in [1,2]]
    module.upsert_keyword_chunks(handles,docs);commit(handles)
    options=dict(task_history_ids=[101]) if source=='task' else dict(meeting_ids=[101])
    module.delete_keyword_chunks(handles,**options,chunk_ids=[1] if individual else None)
    commit(handles)
    found={identity(row) for row in search(module,handles,'release',docs)}
    removed={identity(row) for row in docs if row['source_type']==source and row['parent_id']==101 and (not individual or row['chunk_id']==1)}
    assert found=={identity(row) for row in docs}-removed


def test_tie_group_is_capped_at_initial_limit(keyword):
    module,handles=keyword
    docs=[document(i,source='meeting' if i%2 else 'task',parent=1000+i) for i in range(1,146)]
    module.upsert_keyword_chunks(handles,docs);commit(handles)
    rows=search(module,handles,'release',docs)
    assert len(rows)==100 and len({row['score'] for row in rows})==1
    assert {identity(row) for row in rows}<={identity(row) for row in docs}
    assert [identity(row) for row in rows]==[identity(row) for row in sorted(rows,key=lambda r:(r['source_type']!='meeting',r['chunk_id']))]


@pytest.mark.parametrize('count',[0,1,99,100])
def test_ties_do_not_invent_hits_when_fewer_exist(keyword,count):
    module,handles=keyword;docs=[document(i,parent=1000+i) for i in range(1,count+1)]
    module.upsert_keyword_chunks(handles,docs);commit(handles)
    assert len(search(module,handles,'release',docs))==count


def test_access_filter_is_applied_before_initial_keyword_limit(keyword):
    module,handles=keyword;docs=[document(i,parent=1000+i) for i in range(1,151)]
    module.upsert_keyword_chunks(handles,docs);commit(handles)
    allowed=docs[-3:]
    assert {identity(row) for row in search(module,handles,'release',allowed)}=={identity(row) for row in allowed}


@pytest.mark.parametrize('query',['','!!!','missingword'])
def test_zero_terms_or_unmatched_query_is_empty(keyword,query):
    module,handles=keyword;docs=[document(1)]
    module.upsert_keyword_chunks(handles,docs);commit(handles)
    assert search(module,handles,query,docs)==[]


def test_native_upsert_calls_delete_before_add_without_internal_commit(keyword,monkeypatch):
    module,handles=keyword;events=[];original=module.delete_keyword_chunks
    def deleting(*args,**kwargs):events.append('delete');return original(*args,**kwargs)
    monkeypatch.setattr(module,'delete_keyword_chunks',deleting)
    spy=Mock(wraps=handles['writer'])
    local=handles|{'writer':spy};docs=[document(1)]
    before=deepcopy(docs)
    module.upsert_keyword_chunks(local,docs)
    assert events==['delete'] and docs==before
    assert any(call[0].startswith('add_') for call in spy.method_calls)
    spy.commit.assert_not_called()
    handles['writer'].commit();handles['index'].reload()
    assert len(search(module,handles,'release',docs))==1


def test_reopen_preserves_native_index(keyword,tmp_path):
    module,handles=keyword;docs=[document(1)]
    module.upsert_keyword_chunks(handles,docs);commit(handles)
    # Reopening a reader must not require another writer on the same directory.
    import tantivy
    reopened=tantivy.Index.open(str(tmp_path/'keyword'))
    assert len(module.search_keyword_chunks(reopened,'release',[identity(docs[0])],100))==1


def test_keyword_extension_stops_before_lower_scoring_hits(keyword):
    module,handles=keyword
    docs=[document(i,parent=1000+i) for i in range(1,101)]
    docs.append(document(101,parent=1101,text='release '+'unrelated '*40))
    module.upsert_keyword_chunks(handles,docs);commit(handles)
    rows=search(module,handles,'release',docs)
    assert len(rows)==100 and all(row['chunk_id']!=101 for row in rows)


def test_keyword_open_rejects_file_in_place_of_index_directory(tmp_path):
    pytest.importorskip('tantivy',reason='Native Tantivy required')
    blocked=tmp_path/'blocked';blocked.write_bytes(b'not a directory')
    with pytest.raises((OSError,ValueError,RuntimeError)):
        function(load('keyword'),'open_keyword_index')(blocked)
