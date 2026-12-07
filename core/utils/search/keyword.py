"""Tantivy keyword indexing and ranked access-filtered lookup."""

from pathlib import Path


def open_keyword_index(directory):
    """Open the local Tantivy search files and prepare their schema and analyzer."""
    import tantivy

    path = Path(directory)
    path.mkdir(parents=True, exist_ok=True)
    schema = (tantivy.SchemaBuilder()
              .add_text_field('body', tokenizer_name='en_stem')
              .add_text_field('source_key', tokenizer_name='raw', index_option='basic')
              .add_text_field('chunk_key', stored=True, tokenizer_name='raw', index_option='basic')
              .build())
    index = tantivy.Index(schema, path=str(path))
    return dict(index=index, writer=index.writer())


def delete_keyword_chunks(handles, meeting_ids=(), task_history_ids=(), chunk_ids=None):
    """Remove Tantivy entries by source ID and optional individual chunk IDs."""
    writer = handles['writer']
    for source, parents in (('meeting', meeting_ids), ('task', task_history_ids)):
        for parent in parents:
            key = f'{source}:{parent}'
            if chunk_ids is None:
                writer.delete_documents_by_term('source_key', key)
            else:
                for chunk in chunk_ids:
                    writer.delete_documents_by_term('chunk_key', f'{key}:{chunk}')


def upsert_keyword_chunks(handles, documents):
    """Replace matching Tantivy chunk entries with their new indexed content."""
    from tantivy import Document

    for document in documents:
        source, parent, chunk = (document[key] for key in ('source_type', 'parent_id', 'chunk_id'))
        if source == 'meeting':
            delete_keyword_chunks(handles, meeting_ids=[parent], chunk_ids=[chunk])
        else:
            delete_keyword_chunks(handles, task_history_ids=[parent], chunk_ids=[chunk])
        source_key = f'{source}:{parent}'
        handles['writer'].add_document(Document(body=document['text'], source_key=source_key,
                                                chunk_key=f'{source_key}:{chunk}'))


def search_keyword_chunks(index, query, eligible_keys, initial_limit=100):
    """Retrieve the initial keyword hits without cutting an equal-score boundary group."""
    if not eligible_keys or initial_limit <= 0 or not any(character.isalnum() for character in query):
        return []

    from tantivy import Occur, Query

    key_filter = Query.term_set_query(index.schema, 'chunk_key',
                                      [f'{source}:{parent}:{chunk}' for source, parent, chunk in eligible_keys])
    native_query = Query.boolean_query([
        (Occur.Must, index.parse_query(query, ['body'])),
        (Occur.Must, Query.const_score_query(key_filter, 0.0)),
    ])
    searcher = index.searcher()
    offset = 0
    boundary = None
    rows = []
    while True:
        page = searcher.search(native_query, limit=initial_limit, offset=offset, count=False).hits
        for score, address in page:
            if boundary is not None and score < boundary:
                break
            source, parent, chunk = searcher.doc(address).get_first('chunk_key').split(':')
            rows.append(dict(source_type=source, parent_id=int(parent), chunk_id=int(chunk), score=score))
        else:
            if len(page) == initial_limit:
                if boundary is None:
                    boundary = page[-1][0]
                offset += len(page)
                continue
        break
    return sorted(rows, key=lambda row: (-row['score'], row['source_type'] != 'meeting', row['chunk_id']))
