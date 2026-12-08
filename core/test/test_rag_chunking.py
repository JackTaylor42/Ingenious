"""Exact source ranges, fixed rendering, token boundaries, and native splitter integration."""
from copy import deepcopy

import pytest

from information_support import snapshot
from rag_support import Splitter, function, load, tokenizer

pytestmark=pytest.mark.rag


@pytest.mark.parametrize('text,count',[('',0),('one',1),('one two',2),('世界 café 👩🏽‍💻',3)])
def test_content_token_count_excludes_special_tokens(text,count):
    assert function(load('chunking'),'count_tokens')(tokenizer(),text)==count


def test_sizing_does_not_silently_accept_truncated_input():
    native=tokenizer();native.enable_truncation(max_length=8)
    count=function(load('chunking'),'count_tokens')(native,' '.join(['word']*501))
    assert count==501


@pytest.mark.parametrize('source,expected',[
    ('',[]),('## Empty\n### Empty too\n',[]),('## Empty\n \n\t\n',[]),
    ('preamble\n',[(None,None,'preamble\n')]),
    ('## Topic\nbody\n',[('Topic',None,'body\n')]),
    ('### Orphan\nbody\n',[(None,'Orphan','body\n')]),
    ('## Topic\nlead\n### Action\ndetail\n',[('Topic',None,'lead\n'),('Topic','Action','detail\n')]),
    ('## Same\na\n## Same\nb\n',[('Same',None,'a\n'),('Same',None,'b\n')]),
    ('before\n## Topic\na\n',[(None,None,'before\n'),('Topic',None,'a\n')]),
])
def test_meeting_body_occurrences_and_preamble(source,expected):
    rows=function(load('chunking'),'meeting_bodies')(source)
    assert [(r['heading'],r['subheading'],source[r['start_index']:r['end_index']]) for r in rows]==expected


@pytest.mark.parametrize('body',[
    '```md\n## code heading\n```\n', '> ## quoted heading\n> quoted body\n',
    '- item\n  ### nested heading\n  nested body\n', '#### deeper heading\nbody\n', 'Setext title\n------------\nbody\n',
])
def test_nested_or_unsupported_heading_is_body_text(body):
    source='## Real\n'+body
    rows=function(load('chunking'),'meeting_bodies')(source)
    assert len(rows)==1 and rows[0]['heading']=='Real'
    assert source[rows[0]['start_index']:rows[0]['end_index']]==body


@pytest.mark.parametrize('newline',['\n','\r\n','\r'])
def test_short_meeting_ranges_are_utf8_byte_offsets_and_preserve_original(newline):
    source=newline.join(['## Café','世界 👩🏽‍💻','### Repeated','same text','### Repeated','same text',''])
    splitter=Splitter([])
    rows=function(load('chunking'),'chunk_meeting_summary')(source,tokenizer(),splitter)
    raw=source.encode('utf-8')
    assert len(rows)==3 and not splitter.calls
    assert [raw[r['start_index']:r['end_index']].decode('utf-8') for r in rows]==[
        '世界 👩🏽‍💻'+newline,'same text'+newline,'same text'+newline]
    assert [r['text'] for r in rows]==[raw[r['start_index']:r['end_index']].decode('utf-8') for r in rows]
    assert rows[1]['start_index']!=rows[2]['start_index']


@pytest.mark.parametrize('size,split',[ (499,False),(500,False),(501,True)])
def test_only_oversized_meeting_bodies_call_splitter(size,split):
    body=' '.join(['word']*size)
    fragments=[(0,body[:len('word ')*450-1]),(len('word ')*436,body[len('word ')*436:])]
    splitter=Splitter(fragments)
    rows=function(load('chunking'),'chunk_meeting_summary')('## Heading\n'+body,tokenizer(),splitter)
    assert bool(splitter.calls)==split and len(rows)==(2 if split else 1)
    assert all(r['heading']=='Heading' and r['subheading'] is None for r in rows)


def test_oversized_meeting_offsets_add_body_position_before_utf8_conversion():
    prefix='## Unicode 世界\n### Café\n';body=' '.join(['word']*520)
    offset=5*450
    splitter=Splitter([(0,body[:5*480-1]),(offset,body[offset:])])
    rows=function(load('chunking'),'chunk_meeting_summary')(prefix+body,tokenizer(),splitter)
    assert splitter.calls==[body]
    for row,(index,text) in zip(rows,splitter.fragments):
        assert row['text']==text
        assert row['start_index']==len((prefix+body[:index]).encode())
        assert row['end_index']-row['start_index']==len(text.encode())
        assert row['heading']=='Unicode 世界' and row['subheading']=='Café'


@pytest.mark.parametrize('overview,todos',[('',[]),('line one\nline two',['first','世界']),(' overview ',[' same ','same'])])
def test_task_rendering_exact_labels_order_and_no_trailing_newline(overview,todos):
    row=snapshot(task_name='Task 世界',overview=overview,to_dos=todos);before=deepcopy(row)
    expected='Overview:\n'+overview+'\n\nTo-dos:'
    if todos:expected+='\n'+'\n'.join('- '+item for item in todos)
    assert function(load('chunking'),'render_task_snapshot')(row)==expected
    assert row==before


def test_task_rendering_excludes_mutable_metadata_and_current_label():
    module=load('chunking');row=snapshot()
    a=function(module,'render_task_snapshot')(row)
    changed=row|dict(task_name='Another title',status='complete',due_date=None,assignees=[999],task_visibility='executives',
                     editor=999,meeting_id=123,snapshot_status='historical')
    assert module.render_task_snapshot(changed)==a


@pytest.mark.parametrize('size',[5,500,501])
def test_task_chunking_uses_whole_rendered_snapshot_and_character_offsets(size):
    module=load('chunking');row=snapshot(overview=' '.join(['word']*size))
    text=function(module,'render_task_snapshot')(row)
    split=Splitter([(0,text[:1500]),(1450,text[1450:])])
    chunks=function(module,'chunk_task_snapshot')(row,tokenizer(),split)
    oversized=module.count_tokens(tokenizer(),text)>500
    assert bool(split.calls)==oversized
    for item in chunks:assert text[item['start_index']:item['end_index']]==item['text']
    assert len(chunks)==(2 if oversized else 1)


@pytest.mark.integration
@pytest.mark.parametrize('kind',['meeting','task'])
def test_real_splitter_respects_500_tokens_and_best_effort_overlap(kind):
    native=pytest.importorskip('semantic_text_splitter',reason='User-provisioned native splitter required')
    pytest.importorskip('markdown_it',reason='User-provisioned Markdown parser required')
    module=load('chunking');tok=tokenizer()
    counter=lambda text:len(tok.encode(text,add_special_tokens=False).ids)
    cls=native.MarkdownSplitter if kind=='meeting' else native.TextSplitter
    splitter=cls.from_callback(counter,500,overlap=64)
    body='\n\n'.join(' '.join(f'word{i}' for i in range(400)) for _ in range(4))
    if kind=='meeting':
        source='## Heading\n### Detail\n'+body
        chunks=module.chunk_meeting_summary(source,tok,splitter)
        recover=lambda row:source.encode()[row['start_index']:row['end_index']].decode()
    else:
        row=snapshot(overview=body);source=module.render_task_snapshot(row)
        chunks=module.chunk_task_snapshot(row,tok,splitter)
        recover=lambda row:source[row['start_index']:row['end_index']]
    assert len(chunks)>1
    for row in chunks:assert recover(row)==row['text'] and counter(row['text'])<=500
    for first,second in zip(chunks,chunks[1:]):
        overlap=max(0,first['end_index']-second['start_index'])
        text=source.encode()[second['start_index']:first['end_index']].decode() if kind=='meeting' and overlap else source[second['start_index']:first['end_index']] if overlap else ''
        assert counter(text)<=64


def test_meeting_header_tokens_do_not_count_and_unicode_separator_is_not_a_newline():
    module=load('chunking');body=' '.join(['word']*500)
    heading=' '.join(['heading']*600)
    source='## '+heading+'\n'+body
    splitter=Splitter([])
    rows=function(module,'chunk_meeting_summary')(source,tokenizer(),splitter)
    assert len(rows)==1 and rows[0]['text']==body and not splitter.calls
    text='## Real\nbody\u2028## not a line heading\n'
    bodies=module.meeting_bodies(text)
    assert len(bodies)==1 and text[bodies[0]['start_index']:bodies[0]['end_index']]=='body\u2028## not a line heading\n'


@pytest.mark.parametrize('total',[499,500,501])
def test_task_exact_content_token_threshold(total):
    module=load('chunking');tok=tokenizer();base=snapshot(task_name='Task',overview='',to_dos=[])
    overhead=len(tok.encode(function(module,'render_task_snapshot')(base),add_special_tokens=False).ids)
    row=base|dict(overview=' '.join(['word']*(total-overhead)))
    text=module.render_task_snapshot(row)
    splitter=Splitter([(0,text[:1000]),(950,text[950:])])
    parts=function(module,'chunk_task_snapshot')(row,tok,splitter)
    assert len(tok.encode(text,add_special_tokens=False).ids)==total
    assert len(parts)==(1 if total<=500 else 2)


def test_separate_small_subheadings_are_never_accumulated():
    body=' '.join(['word']*200)+'\n'
    source='## Topic\n### First\n'+body+'### Second\n'+body
    splitter=Splitter([])
    parts=function(load('chunking'),'chunk_meeting_summary')(source,tokenizer(),splitter)
    assert len(parts)==2 and [row['subheading'] for row in parts]==['First','Second']
    assert [row['text'] for row in parts]==[body,body] and not splitter.calls


@pytest.mark.integration
@pytest.mark.parametrize('kind',['meeting','task'])
def test_real_splitters_provide_overlap_when_word_boundaries_allow_it(kind):
    native=pytest.importorskip('semantic_text_splitter',reason='User-provisioned native splitter required')
    pytest.importorskip('markdown_it',reason='User-provisioned Markdown parser required')
    module=load('chunking');tok=tokenizer()
    counter=lambda text:len(tok.encode(text,add_special_tokens=False).ids)
    cls=native.MarkdownSplitter if kind=='meeting' else native.TextSplitter
    splitter=cls.from_callback(counter,500,overlap=64)
    text=' '.join(['word']*1200)
    if kind=='meeting':
        source='## Topic\n'+text
        parts=module.chunk_meeting_summary(source,tok,splitter)
        source=source.encode()
    else:
        row=snapshot(overview=text);source=module.render_task_snapshot(row)
        parts=module.chunk_task_snapshot(row,tok,splitter)
    overlaps=[]
    for first,second in zip(parts,parts[1:]):
        overlap=source[second['start_index']:first['end_index']] if second['start_index']<first['end_index'] else ''
        overlaps.append(counter(overlap.decode() if isinstance(overlap,bytes) else overlap))
    assert overlaps and any(size>0 for size in overlaps) and all(size<=64 for size in overlaps)
