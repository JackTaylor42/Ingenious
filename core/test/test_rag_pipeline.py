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
    meeting=await add_meeting(p,org,transcript_status='ready')
    markdown='## Release\n### Owners\nConfirm the release owners.\n'
    (tmp_path/f'{meeting}.md').write_bytes(markdown.encode())
    await function(indexing,'embed_index_task_history')(p.pool,shared,ids)
    await function(indexing,'embed_index_meeting_summary')(p.pool,shared,meeting,markdown)
    results=await function(retrieval,'search_chunks')(p.pool,shared,p.user,'release',org_id=org,caller_timezone=ZoneInfo('UTC'))
    assert {row['source_type'] for row in results}=={'task','meeting'}
    assert all('release' in row['text'].lower() for row in results)
    assert all('embedding' not in row and 'score' not in row for row in results)
    assert all(row['org_id']==org for row in results)
    assert next(row for row in results if row['source_type']=='task')['task_id']==task
    async with p.pool.connection() as connection:
        assert (await load('utils.db.meetings').load_meeting_row(connection,meeting))['transcript_status']=='ready'
    function(keyword,'delete_keyword_chunks')(handles,task_history_ids=ids)
    handles['writer'].commit();handles['index'].reload()
    async with p.pool.connection() as connection:
        await load('tasks').delete_task(connection,task)
    results=await retrieval.search_chunks(p.pool,shared,p.user,'release',org_id=org,caller_timezone=ZoneInfo('UTC'))
    assert all(row['source_type']=='meeting' for row in results)
