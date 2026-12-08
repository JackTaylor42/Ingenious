"""Real database, source files, tokenizer, splitters and Tantivy; only ONNX outputs are scripted."""
from zoneinfo import ZoneInfo

import pytest

from rag_support import function, load, resources, tokenizer, vector
from test_postgres import postgres, create_organization
from test_information_postgres import add_meeting, add_task

pytestmark=[pytest.mark.rag,pytest.mark.database,pytest.mark.integration]


async def test_native_source_to_both_searches_and_recovered_passages(postgres,tmp_path,monkeypatch):
    pytest.importorskip('tantivy',reason='Native Tantivy required')
    native=pytest.importorskip('semantic_text_splitter',reason='Native splitter required')
    pytest.importorskip('markdown_it',reason='Markdown parser required')
    p=postgres;org=await create_organization(p);tok=tokenizer()
    keyword=load('keyword');embedding=load('embedding');indexing=load('indexing');retrieval=load('retrieval')
    handles=function(keyword,'open_keyword_index')(tmp_path/'keyword')
    count=lambda text:len(tok.encode(text,add_special_tokens=False).ids)
    shared=resources(session=object(),tokenizer=tok,
        markdown_splitter=native.MarkdownSplitter.from_callback(count,500,overlap=64),
        text_splitter=native.TextSplitter.from_callback(count,500,overlap=64),**handles)
    def encode(model,texts):return [vector(0 if 'release' in text.lower() else 1) for text in texts]
    monkeypatch.setattr(embedding,'_embed_batch',encode)
    monkeypatch.setenv('TRANSCRIPT_DIRECTORY',str(tmp_path))
    shared['transcript_directory']=tmp_path
    task,ids=await add_task(p,org,[dict(task_name='Release checklist',overview='Confirm release owners',assignees=[p.user])])
    meeting=await add_meeting(p,org,meeting_title='TS3010d Detailed Design',transcript_status='ready')
    markdown='## Release\n### Owners\nConfirm the release owners.\n'
    (tmp_path/f'{meeting}.md').write_bytes(markdown.encode())
    await function(indexing,'embed_index_task_history')(p.pool,shared,ids)
    await function(indexing,'embed_index_meeting_summary')(p.pool,shared,meeting,markdown,'TS3010d Detailed Design')
    results=await function(retrieval,'search_chunks')(p.pool,shared,p.user,'release',org_id=org,caller_timezone=ZoneInfo('UTC'))
    assert {row['Source type'] for row in results}=={'task','meeting'}
    assert all('release' in row['Passage text'].lower() for row in results)
    assert all('embedding' not in row and 'score' not in row for row in results)
    assert all(not {'chunk_id','chunk_ids'} & row.keys() for row in results)
    assert all(row['Organization ID']==org for row in results)
    task_result=next(row for row in results if row['Source type']=='task')
    assert task_result['Task ID']==task and task_result['Assignee user IDs']==[p.user]
    assert task_result['Task name']=='Release checklist' and 'checklist' not in task_result['Passage text'].lower()
    assert task_result['Task visibility']=='all' and task_result['Produced by']=='manual edition'
    assert task_result['Source meeting ID'] is None and task_result['Editor user ID']==p.user
    meeting_result=next(row for row in results if row['Source type']=='meeting')
    assert meeting_result['Meeting title']=='TS3010d Detailed Design' and meeting_result['Meeting visibility']=='all'
    assert 'TS3010d' not in meeting_result['Passage text']
    assert handles['index'].searcher().search(handles['index'].parse_query('TS3010d',['body']),limit=10).hits
    assert handles['index'].searcher().search(handles['index'].parse_query('checklist',['body']),limit=10).hits
    assert meeting_result['Registered by user ID']==p.user
    assert meeting_result['Zoom summary processing status']=='ready' and meeting_result['Summary/task extraction processing status']=='pending'
    assert meeting_result['Actual meeting time'] is None and meeting_result['Zoom meeting UUID'] is None
    assert meeting_result['Zoom occurrence ID'] is None
    assert not {'start_index','end_index','Source start index','Source end index'} & meeting_result.keys()
    title_results=await retrieval.search_chunks(p.pool,shared,p.user,'TS3010d',org_id=org,caller_timezone=ZoneInfo('UTC'))
    assert any(row['Meeting ID']==meeting for row in title_results if row['Source type']=='meeting')
    task_results=await retrieval.search_chunks(p.pool,shared,p.user,'checklist',org_id=org,caller_timezone=ZoneInfo('UTC'))
    assert any(row['Task ID']==task for row in task_results if row['Source type']=='task')
    async with p.pool.connection() as connection:
        assert (await load('utils.db.meetings').load_meeting_row(connection,meeting))['transcript_status']=='ready'
    function(keyword,'delete_keyword_chunks')(handles,task_history_ids=ids)
    handles['writer'].commit();handles['index'].reload()
    async with p.pool.connection() as connection:
        await load('tasks').delete_task(connection,task)
    results=await retrieval.search_chunks(p.pool,shared,p.user,'release',org_id=org,caller_timezone=ZoneInfo('UTC'))
    assert all(row['Source type']=='meeting' for row in results)
