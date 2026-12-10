"""Coordinate source indexing after its owning transaction has committed."""

import asyncio
import logging
from functools import partial

from utils.common.guards import shield_operation
from utils.common.settings import integer_setting
from utils.db.chunks import save_meeting_chunks, save_task_chunks
from utils.db.tasks import load_task_histories
from utils.search.chunking import chunk_meeting_summary, chunk_task_snapshot, count_tokens
from utils.search.embedding import embed_texts
from utils.search.keyword import delete_keyword_chunks, upsert_keyword_chunks


logger = logging.getLogger(__name__)


async def prepare_meeting_chunks(markdown, meeting_title, resources):
    """Prepare all embeddings for one meeting before storing any chunks."""
    from semantic_text_splitter import MarkdownSplitter

    tokenizer = resources['tokenizer']
    prefix = f'Meeting title: {meeting_title}\n\n'
    budget = integer_setting('CHUNK_MAX_TOKENS', maximum=512)
    overlap = integer_setting('CHUNK_OVERLAP_TOKENS', minimum=0)
    limit = budget - count_tokens(tokenizer, prefix)
    if limit < 1:
        raise ValueError('Meeting title exceeds embedding input limit')
    # Reserve token space for the title before splitting the body.
    splitter = MarkdownSplitter.from_callback(partial(count_tokens, tokenizer), limit,
                                              overlap=min(overlap, limit - 1), trim=False)
    chunks = await asyncio.to_thread(chunk_meeting_summary, markdown, tokenizer, splitter, limit)
    texts = [prefix + chunk['text'] for chunk in chunks]
    # Double check length.
    if await asyncio.to_thread(max, map(partial(count_tokens, tokenizer), texts), default=0) > budget:
        raise ValueError('Prepared meeting chunk exceeds its token budget')
    embeddings = await embed_texts(resources, texts)
    return [chunk | dict(search_text=text, embedding=embedding)
            for chunk, text, embedding in zip(chunks, texts, embeddings, strict=True)]


async def prepare_task_chunks(history, resources):
    """Prepare all embeddings for one task history before storing any chunks."""
    from semantic_text_splitter import TextSplitter

    tokenizer = resources['tokenizer']
    prefix = f"Task name: {history['task_name']}\n\n"
    budget = integer_setting('CHUNK_MAX_TOKENS', maximum=512)
    overlap = integer_setting('CHUNK_OVERLAP_TOKENS', minimum=0)
    limit = budget - count_tokens(tokenizer, prefix)
    if limit < 1:
        raise ValueError('Task name exceeds embedding input limit')
    splitter = TextSplitter.from_callback(partial(count_tokens, tokenizer), limit,
                                          overlap=min(overlap, limit - 1), trim=False)
    chunks = await asyncio.to_thread(chunk_task_snapshot, history, tokenizer, splitter, limit)
    texts = [prefix + chunk['text'] for chunk in chunks]
    if await asyncio.to_thread(max, map(partial(count_tokens, tokenizer), texts), default=0) > budget:
        raise ValueError('Prepared task chunk exceeds its token budget')
    embeddings = await embed_texts(resources, texts)
    return [chunk | dict(search_text=text, embedding=embedding)
            for chunk, text, embedding in zip(chunks, texts, embeddings, strict=True)]


async def embed_index_task_history(pool, resources, history_ids):
    """Embedding and indexing of newly committed task snapshots."""
    if resources.get('tokenizer') is None:
        return
    # Deduplicate.
    for history_id in dict.fromkeys(history_ids):
        try:
            # Check if the history ID is valid.
            async with pool.connection() as connection:
                histories = await load_task_histories(connection, [history_id])
            history = next((row for row in histories if row['task_history_id'] == history_id), None)
            if history is None:
                continue
            chunks = await prepare_task_chunks(history, resources)
            if not chunks:
                continue
            # Save embedded chunks and retrieve chunk IDs.
            async with pool.connection() as connection:
                saved = await save_task_chunks(connection, history_id, chunks)
            # Update the keyword database.
            documents = [row | dict(source_type='task', parent_id=history_id, text=chunk['search_text'])
                         for row, chunk in zip(saved, chunks, strict=True)]
            await publish_keyword_changes(resources, [], [], documents)
        except Exception as error:
            logger.warning('Task history indexing failed', extra=dict(error_type=type(error).__name__))


async def embed_index_meeting_summary(pool, resources, meeting_id, markdown, meeting_title):
    """Embedding and indexing of a saved meeting."""
    if resources.get('tokenizer') is None:
        return
    try:
        chunks = await prepare_meeting_chunks(markdown, meeting_title, resources)
        if not chunks:
            return
        async with pool.connection() as connection:
            saved = await save_meeting_chunks(connection, meeting_id, chunks)
        documents = [row | dict(source_type='meeting', parent_id=meeting_id, text=chunk['search_text'])
                     for row, chunk in zip(saved, chunks, strict=True)]
        await publish_keyword_changes(resources, [], [], documents)
    except Exception as error:
        logger.warning('Meeting indexing failed', extra=dict(error_type=type(error).__name__))


async def publish_keyword_changes(resources, removed_meeting_ids, removed_history_ids, documents):
    """Publish a source batch to Tantivy to update keyword indexing."""
    index, writer = resources.get('index'), resources.get('writer')
    if index is None or writer is None or not (removed_meeting_ids or removed_history_ids or documents):
        return

    def publish():
        """Keep one writer batch together so failure cannot spill into the next write."""
        try:
            delete_keyword_chunks(resources, removed_meeting_ids, removed_history_ids)
            upsert_keyword_chunks(resources, documents)
            writer.commit()
        except Exception as error:
            logger.warning('Keyword publication failed before commit', extra=dict(error_type=type(error).__name__))
            try:
                writer.rollback()
            except Exception as rollback_error:
                resources.update(index=None, writer=None)
                logger.warning('Keyword writer rollback failed', extra=dict(error_type=type(rollback_error).__name__))
            return
        try:
            index.reload()
        except Exception as error:
            logger.warning('Keyword reload failed after commit', extra=dict(error_type=type(error).__name__))

    async with resources['writer_lock']:
        if resources.get('writer') is writer:
            await shield_operation(publish)
