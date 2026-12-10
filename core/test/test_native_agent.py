import asyncio

import pytest

from support import native_graph

pytestmark=pytest.mark.integration


async def final(graph,messages,**kwargs):
    async with asyncio.timeout(2):
        async with await graph.astream_events({'messages':messages},version='v3',**kwargs) as stream:
            text=[]
            async for message in stream.messages:
                async for delta in message.text:text.append(delta)
            return text, (await stream.output())['messages']


async def test_native_tools_concurrent_once_and_final_history(messages):
    from langchain_core.tools import tool
    entered=[];both=asyncio.Event()
    @tool
    async def rendezvous(value:int)->str:
        """Return a value after both sibling calls start."""
        entered.append(value)
        if len(entered)==2:both.set()
        await both.wait()
        return str(value)
    calls=[{'name':'rendezvous','args':{'value':i},'id':str(i),'type':'tool_call'} for i in [1,2]]
    graph,model=native_graph([[messages.AIMessageChunk(content='',tool_calls=calls)],
                              [messages.AIMessageChunk(content='done')]],tools=[rendezvous])
    text,history=await final(graph,[messages.HumanMessage(content='go',id='41')])
    assert sorted(entered)==[1,2] and model.calls==2
    results=[m for m in history if isinstance(m,messages.ToolMessage)]
    assert len(results)==2 and {m.tool_call_id for m in results}=={'1','2'}
    assert ''.join(text)=='done' and history[-1].text=='done'


@pytest.mark.parametrize('case',['unknown','arguments','runtime'])
async def test_native_tool_failure_policy(messages,case):
    from langchain_core.tools import tool
    calls=[]
    @tool
    async def example(value:int)->str:
        """Return the requested integer."""
        calls.append(value)
        if case=='runtime':raise RuntimeError('tool execution failed')
        return str(value)
    call={'name':'absent' if case=='unknown' else 'example',
          'args':{'value':'invalid'} if case=='arguments' else {'value':1},'id':'c','type':'tool_call'}
    graph,model=native_graph([[messages.AIMessageChunk(content='',tool_calls=[call])],
                              [messages.AIMessageChunk(content='explained')]],tools=[example])
    if case=='runtime':
        with pytest.raises(RuntimeError):await final(graph,[messages.HumanMessage(content='x')])
        assert calls==[1] and model.calls==1
    else:
        _,history=await final(graph,[messages.HumanMessage(content='x')])
        result=next(m for m in history if isinstance(m,messages.ToolMessage))
        assert result.status=='error' and result.tool_call_id=='c' and calls==[]
        assert model.calls==2


async def test_later_identical_tool_call_is_not_blocked(messages):
    from langchain_core.tools import tool
    called=[]
    @tool
    async def repeat(value:int)->str:
        """Return the provided integer."""
        called.append(value);return str(value)
    chunks=[messages.AIMessageChunk(content='',tool_calls=[{'name':'repeat','args':{'value':1},'id':str(i),'type':'tool_call'}]) for i in [1,2]]
    graph,model=native_graph([[chunks[0]],[chunks[1]],[messages.AIMessageChunk(content='done')]],tools=[repeat])
    _,history=await final(graph,[messages.HumanMessage(content='twice')])
    assert called==[1,1] and model.calls==3
    assert len([m for m in history if isinstance(m,messages.ToolMessage)])==2
