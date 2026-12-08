"""Exact source ranges for token-bounded passages."""

import re
from copy import copy


def count_tokens(tokenizer, text):
    """Measure chunk size using the embedding model tokenizer without special tokens."""
    if tokenizer.truncation is not None or tokenizer.padding is not None:
        tokenizer = copy(tokenizer)
        tokenizer.no_truncation()
        tokenizer.no_padding()
    return len(tokenizer.encode(text, add_special_tokens=False).ids)


def meeting_bodies(markdown):
    """Locate meeting-summary bodies without losing ordinary unheaded content."""
    from markdown_it import MarkdownIt

    line_offsets = [0, *(match.end() for match in re.finditer(r'\r\n|\r|\n', markdown))]
    line_offsets.append(len(markdown))
    bodies = []
    start = 0
    heading = subheading = None
    tokens = MarkdownIt('commonmark').parse(markdown)
    for index, token in enumerate(tokens):
        if token.type != 'heading_open' or token.level or token.markup not in ('##', '###'):
            continue
        first, after = token.map
        end = line_offsets[first]
        if markdown[start:end].strip():
            bodies.append(dict(start_index=start, end_index=end, heading=heading, subheading=subheading))
        title = tokens[index + 1].content
        if token.markup == '##':
            heading, subheading = title, None
        else:
            subheading = title
        start = line_offsets[after]
    if markdown[start:].strip():
        bodies.append(dict(start_index=start, end_index=len(markdown), heading=heading, subheading=subheading))
    return bodies


def chunk_meeting_summary(markdown, tokenizer, splitter, max_tokens=500):
    """Split meeting bodies into token-bounded chunks with original-file byte ranges."""
    chunks = []
    for body in meeting_bodies(markdown):
        start = body['start_index']
        text = markdown[start:body['end_index']]
        fragments = [(0, text)] if count_tokens(tokenizer, text) <= max_tokens else splitter.chunk_indices(text)
        for offset, fragment in fragments:
            if not fragment.strip():
                continue
            chunks.append(body | dict(start_index=start + offset, end_index=start + offset + len(fragment), text=fragment))

    positions = sorted({chunk[key] for chunk in chunks for key in ('start_index', 'end_index')})
    offsets = {}
    previous = size = 0
    for position in positions:
        size += len(markdown[previous:position].encode('utf-8'))
        offsets[position] = size
        previous = position
    for chunk in chunks:
        chunk['start_index'] = offsets[chunk['start_index']]
        chunk['end_index'] = offsets[chunk['end_index']]
    return chunks


def render_task_snapshot(history):
    """Produce stable task source text for chunking and passage recovery."""
    return '\n'.join([
        'Overview:', history['overview'], '', 'To-dos:',
        *(f'- {item}' for item in history['to_dos']),
    ])


def chunk_task_snapshot(history, tokenizer, splitter, max_tokens=500):
    """Split one rendered task snapshot into token-bounded chunks with character ranges."""
    text = render_task_snapshot(history)
    fragments = [(0, text)] if count_tokens(tokenizer, text) <= max_tokens else splitter.chunk_indices(text)
    return [dict(start_index=start, end_index=start + len(fragment), text=fragment)
            for start, fragment in fragments if fragment.strip()]
