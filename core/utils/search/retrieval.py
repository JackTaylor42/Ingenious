"""Rank accessible keyword and vector results before recovering their source text."""

import asyncio
import json
import logging
from collections import defaultdict
from datetime import date
from math import hypot, sumprod

from utils.common.settings import integer_setting, setting
from utils.common.verify import validate_id
from utils.db.chunks import _ELIGIBLE_CHUNKS, _eligibility_parameters, load_chunk_passages, load_chunks, load_visible_chunk_keys
from utils.search.embedding import embed_texts
from utils.search.keyword import search_keyword_chunks


logger = logging.getLogger(__name__)


async def keyword_search_chunks(pool, index, user_id, query, *, initial_limit=integer_setting('SEARCH_INITIAL_LIMIT'),
                                candidate_limit=integer_setting('SEARCH_CANDIDATE_LIMIT'), **filters):
    """Collect filtered keyword candidates without loading their source content."""
    if index is None:
        return []
    try:
        async with pool.connection() as connection:
            keys = await load_visible_chunk_keys(connection, user_id, **filters)
        if not keys:
            return []
        # Keyword search from Tantivy.
        hits = await asyncio.to_thread(search_keyword_chunks, index, query, keys, initial_limit)
        if not hits:
            return []
        keys = [(row['source_type'], row['parent_id'], row['chunk_id']) for row in hits]
        # Get the actual data from PostgreSQL.
        async with pool.connection() as connection:
            rows = await load_chunks(connection, user_id, keys)
        rows = {(row['source_type'], row['parent_id'], row['chunk_id']): row for row in rows}
        # Append score to the chunk rows.
        candidates = []
        for key, hit in zip(keys, hits, strict=True):
            if key in rows:
                candidate = rows[key] | {'score': hit['score']}
                candidates.append(candidate)
        # Cap candidates after limiting task histories.
        return [row | dict(rank=rank) for rank, row in enumerate(
            limit_task_histories(candidates, candidate_limit=candidate_limit), 1)]
    except Exception as error:
        logger.warning('Keyword search failed', extra=dict(error_type=type(error).__name__))
        return []


async def semantic_search_chunks(pool, user_id, query_vector, *, initial_limit=integer_setting('SEARCH_INITIAL_LIMIT'),
                                candidate_limit=integer_setting('SEARCH_CANDIDATE_LIMIT'), **filters):
    """Collect filtered semantic candidates without loading their source content."""
    try:
        # cos sim is 1 - cos dist. <=> calculates cos dist.
        async with pool.connection() as connection:
            cursor = await connection.execute(
                _ELIGIBLE_CHUNKS + """
                SELECT eligible.*, 1 - (embedding <=> %s::vector) AS score
                FROM eligible
                ORDER BY score DESC, source_type, chunk_id
                LIMIT %s
                """,
                (*_eligibility_parameters(user_id, **filters), json.dumps(query_vector), initial_limit),
            )
            rows = await cursor.fetchall()
        # Apply task limit.
        return [row | dict(rank=rank) for rank, row in enumerate(
            limit_task_histories(rows, candidate_limit=candidate_limit), 1)]
    except Exception as error:
        logger.warning('Semantic search failed', extra=dict(error_type=type(error).__name__))
        return []


def reciprocal_rank_fusion(keyword, semantic, rank_constant=integer_setting('SEARCH_FUSION_RANK_CONSTANT')):
    """Combine keyword and semantic rankings while deduplicating identical chunk hits."""
    candidates = {}
    for rows in (keyword, semantic):
        for rank, row in enumerate(rows, 1):
            key = row['source_type'], row['parent_id'], row['chunk_id']
            if key not in candidates:
                candidates[key] = row | dict(rrf_score=0.0)
            candidates[key]['rrf_score'] += 1 / (rank_constant + rank)
    return sorted(candidates.values(),
                  key=lambda row: (-row['rrf_score'], row['source_type'] != 'meeting', row['chunk_id']))


def limit_task_histories(rows, history_limit=integer_setting('SEARCH_TASK_HISTORY_LIMIT'),
                         candidate_limit=integer_setting('SEARCH_CANDIDATE_LIMIT')):
    """Apply the history cap while collecting count-limited candidates."""
    if candidate_limit == 0:
        return []
    histories = defaultdict(set)
    candidates = []
    for row in rows:
        if row['source_type'] == 'task':
            # Get the recorded set of the task_id, skip if the size reached the limit, and add to set if not.
            task = histories[row['task_id']]
            history = row['task_history_id']
            if history not in task and len(task) >= history_limit:
                continue
            task.add(history)
        # Add to total count and stop if reaches total limit.
        candidates.append(row)
        if len(candidates) == candidate_limit:
            break
    return candidates


def select_mmr_chunks(candidates, query_vector, limit=integer_setting('SEARCH_RESULT_LIMIT'), relevance_weight=None):
    """Select relevant chunks while reducing repeated information among results."""
    if relevance_weight is None:
        relevance_weight = float(setting('SEARCH_MMR_RELEVANCE'))
        if not 0 <= relevance_weight <= 1:
            raise ValueError('SEARCH_MMR_RELEVANCE must be between 0 and 1.')
    if not candidates or limit <= 0:
        return []

    def unit(vector):
        """Normalize once so every subsequent dot product is cosine similarity."""
        vector = json.loads(vector) if isinstance(vector, str) else vector
        norm = hypot(*vector)
        return [value / norm for value in vector] if norm else vector

    candidates = sorted(candidates, key=lambda row: (
        -row['rrf_score'], row['source_type'] != 'meeting', row['chunk_id']))
    query = unit(query_vector)
    vectors = [unit(row['embedding']) for row in candidates]
    # Dot product of query and chunk embeddings.
    relevance = [sumprod(query, vector) for vector in vectors]
    # Start with 0 redundancy.
    redundancy = [0.0] * len(vectors)
    # Remaining and selected chunks
    remaining = dict.fromkeys(range(len(vectors)))
    selected = []
    # Choose up to limit chunks.
    for _ in range(min(limit, len(candidates))):
        # Select the best chunk based on MMR score.
        best = max(remaining, key=lambda i: relevance_weight * relevance[i] - (1 - relevance_weight) * redundancy[i])
        selected.append(candidates[best])
        del remaining[best]
        # Add the similarity to the selected chunk as redundancy of all remaining chunks.
        for i in remaining:
            redundancy[i] = max(redundancy[i], sumprod(vectors[best], vectors[i]))
    return selected


def merge_passage_ranges(selected):
    """Combine overlapping selected ranges without repeating their shared text."""
    groups = defaultdict(list)
    # Append all chunks of the same source in one list.
    for rank, row in enumerate(selected):
        groups[row['source_type'], row['parent_id'], row.get('heading'), row.get('subheading')].append((rank, row))

    merged = []
    for group in groups.values():
        passage = None
        for rank, row in sorted(group, key=lambda item: item[1]['start_index']):
            start, end = row['start_index'], row['end_index']
            fragment = dict(chunk_id=row['chunk_id'], start_index=start, end_index=end)
            # Disjoint meeting body occurrences cannot have overlapping source byte ranges.
            if passage is None or passage['end_index'] <= start:
                passage = {key: row[key] for key in ('source_type', 'parent_id', 'start_index', 'end_index')}
                passage.update(first_rank=rank, ranges=[(rank, fragment)],
                               heading=row.get('heading'), subheading=row.get('subheading'))
                merged.append(passage)
            # Merge the chunks into one passage using the highest rank.
            else:
                passage['end_index'] = max(passage['end_index'], end)
                passage['first_rank'] = min(passage['first_rank'], rank)
                passage['ranges'].append((rank, fragment))
    merged.sort(key=lambda row: row['first_rank'])
    for row in merged:
        del row['first_rank']
        row['ranges'] = [fragment for _, fragment in sorted(row['ranges'])]
        row['chunk_ids'] = [fragment['chunk_id'] for fragment in row['ranges']]
    return merged


async def search_chunks(pool, resources, user_id, query, *, caller_timezone, org_id=None,
                        creation_start_date=None, creation_end_date=None, due_start_date=None,
                        due_end_date=None, assignee_ids=None):
    """Coordinate filtered hybrid search."""
    if not isinstance(query, str) or not query.strip():
        return []
    try:
        tokenizer = resources.get('tokenizer')
        embedding_available = resources.get('session') is not None and tokenizer is not None
        if not embedding_available and resources.get('index') is None:
            return []
        if tokenizer is not None:
            if len(tokenizer.encode(query, add_special_tokens=True).ids) > 512:
                return []
        if org_id is not None:
            validate_id(org_id, 'org_id')
        for assignee_id in assignee_ids or ():
            validate_id(assignee_id, 'assignee_id')
        dates = [creation_start_date, creation_end_date, due_start_date, due_end_date]
        for index, value in enumerate(dates):
            if value is None or type(value) is date:
                continue
            dates[index] = date.fromisoformat(value)
            if dates[index].isoformat() != value:
                return []
        creation_start, creation_end, due_start, due_end = dates
        if any(start is not None and end is not None and start > end
               for start, end in ((creation_start, creation_end), (due_start, due_end))):
            return []
        filters = dict(org_id=org_id, creation_start_date=creation_start, creation_end_date=creation_end,
                       due_start_date=due_start, due_end_date=due_end, assignee_ids=assignee_ids,
                       caller_timezone=caller_timezone)

        async def keyword_candidates():
            """Keep an ordinary keyword failure from interrupting semantic search."""
            try:
                return await keyword_search_chunks(pool, resources.get('index'), user_id, query, **filters)
            except Exception as error:
                logger.warning('Keyword candidate collection failed', extra=dict(error_type=type(error).__name__))
                return []

        async def semantic_candidates():
            """Keep the query vector for MMR even if semantic retrieval fails."""
            if not embedding_available:
                return None, []
            try:
                query_vector, = await embed_texts(resources, [query])
            except Exception as error:
                logger.warning('Query embedding failed', extra=dict(error_type=type(error).__name__))
                return None, []
            try:
                return query_vector, await semantic_search_chunks(pool, user_id, query_vector, **filters)
            except Exception as error:
                logger.warning('Semantic candidate collection failed', extra=dict(error_type=type(error).__name__))
                return query_vector, []

        # Get both results
        async with asyncio.TaskGroup() as group:
            keyword = group.create_task(keyword_candidates())
            semantic = group.create_task(semantic_candidates())
        keyword_rows = keyword.result()
        query_vector, semantic_rows = semantic.result()
        # Empty result if both searches are unavailable.
        if not keyword_rows and not semantic_rows:
            return []
        # Fall back to the same result limit for keyword-only search.
        if query_vector is None:
            selected = keyword_rows[:integer_setting('SEARCH_RESULT_LIMIT')]
        else:
            # Limit task history again after fusion and perform MMR.
            fused = limit_task_histories(reciprocal_rank_fusion(keyword_rows, semantic_rows), candidate_limit=None)
            selected = select_mmr_chunks(fused, query_vector)
        # Resolve authorized identities again after ranking, before opening source content.
        keys = [(row['source_type'], row['parent_id'], row['chunk_id']) for row in selected]
        async with pool.connection() as connection:
            current = await load_chunks(connection, user_id, keys)
        current = {(row['source_type'], row['parent_id'], row['chunk_id']): row for row in current}
        selected = [current[key] for key in keys if key in current]
        if not selected:
            return []
        # Finally load the actual chunks.
        return await load_chunk_passages(pool, merge_passage_ranges(selected), resources.get('transcript_directory'),
                                         caller_timezone, user_id=user_id)
    except Exception as error:
        logger.warning('Passage search failed', extra=dict(error_type=type(error).__name__))
        return []
