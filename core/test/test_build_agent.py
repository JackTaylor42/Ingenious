import asyncio
import copy
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from support import bind,unpack_built


@pytest.fixture
def construction(modules,monkeypatch):
    import httpx
    module=modules('agent')
    made=[];calls=[]
    controls=SimpleNamespace(stage=None,error=RuntimeError('construction failed'),close_error=False)
    class SyncClient(httpx.Client):
        def __init__(self,*args,**kwargs):
            if controls.stage=='sync_client':raise controls.error
            super().__init__(transport=httpx.MockTransport(lambda r: httpx.Response(200)),**kwargs)
            self.closes=0;made.append(self)
        def close(self):
            self.closes+=1
            super().close()
            if controls.close_error:raise RuntimeError('close failed')
    class AsyncClient(httpx.AsyncClient):
        def __init__(self,*args,**kwargs):
            if controls.stage=='async_client':raise controls.error
            super().__init__(transport=httpx.MockTransport(lambda r: httpx.Response(200)),**kwargs)
            self.closes=0;made.append(self)
        async def aclose(self):
            self.closes+=1
            await super().aclose()
    monkeypatch.setattr(httpx,'Client',SyncClient)
    monkeypatch.setattr(httpx,'AsyncClient',AsyncClient)
    def model(*args,**kwargs):
        calls.append(kwargs)
        if controls.stage=='model':raise controls.error
        if kwargs.get('model_provider')=='nvidia':return SimpleNamespace()
        if kwargs.get('model_provider')=='openrouter':return SimpleNamespace(client=kwargs['client'])
        return SimpleNamespace(client=kwargs.get('http_client') or SyncClient(),
                               async_client=kwargs.get('http_async_client') or AsyncClient())
    graph=object()
    def agent(*args,**kwargs):
        if controls.stage=='agent':raise controls.error
        assert not kwargs.get('middleware') and not kwargs.get('checkpointer')
        assert 'recursion_limit' not in kwargs
        return graph
    bind(monkeypatch,module,'init_chat_model',model)
    bind(monkeypatch,module,'ChatCerebras',model)
    bind(monkeypatch,module,'create_agent',agent)
    import openrouter
    def sdk_client(**kwargs):
        if controls.stage=='sdk':raise controls.error
        return sdk.result
    sdk=Mock(side_effect=sdk_client)
    sdk.result=SimpleNamespace()
    monkeypatch.setattr(openrouter,'OpenRouter',sdk)
    if hasattr(module,'OpenRouter'):monkeypatch.setattr(module,'OpenRouter',sdk)
    return SimpleNamespace(module=module,made=made,calls=calls,controls=controls,graph=graph,sdk=sdk)


@pytest.mark.parametrize('provider,retries',[(provider,retries)
    for provider in ['cerebras','groq','mistralai','nvidia','openrouter']
    for retries in ([0] if provider=='nvidia' else [0,2])])
async def test_native_constructor_parameters_and_ownership(construction,candidate,provider,retries):
    c=construction;candidate['model_provider']=provider
    candidate.update(max_tokens=8192,max_retries=retries)
    if provider=='nvidia':
        candidate.pop('max_retries');candidate['max_completion_tokens']=candidate.pop('max_tokens')
    before=copy.deepcopy(candidate)
    result=await c.module.build_agent(candidate,'Fixed chat prompt',[])
    agent,clients=unpack_built(result)
    assert agent is c.graph and candidate==before
    kwargs=c.calls[0]
    assert kwargs['api_key']==candidate['api_key'] and kwargs['model']==candidate['model']
    assert 'weight' not in kwargs and 'api_key_env' not in kwargs
    if provider=='cerebras':assert 'model_provider' not in kwargs
    else:assert kwargs['model_provider']==provider
    if provider=='nvidia':assert kwargs['max_completion_tokens']==8192 and 'max_retries' not in kwargs
    else:assert kwargs['max_tokens']==8192 and kwargs['max_retries']==retries
    if provider=='openrouter':
        policy=c.sdk.call_args.kwargs['retry_config']
        # Positive retries use the native SDK window; zero disables its default.
        if retries:
            assert policy.backoff.max_elapsed_time==retries*150_000
        else:
            assert policy is None
        assert kwargs['client'] is c.sdk.result
    assert all(x.closes==0 for x in clients)
    for client in c.made:
        if hasattr(client,'aclose'):await client.aclose()
        else:client.close()


@pytest.mark.parametrize('provider',['cerebras','groq','mistralai','nvidia','openrouter'])
@pytest.mark.parametrize('stage',['model','agent'])
@pytest.mark.parametrize('cancel',[False,True])
async def test_failed_construction_cleans_locally(construction,candidate,stage,cancel,provider):
    candidate['model_provider']=provider
    if provider=='nvidia':
        candidate.pop('max_retries');candidate['max_completion_tokens']=candidate.pop('max_tokens')
    c=construction;c.controls.stage=stage
    error=asyncio.CancelledError() if cancel else RuntimeError('original failure')
    c.controls.error=error
    with pytest.raises(type(error)) as raised:await c.module.build_agent(candidate,'Fixed chat prompt',[])
    assert raised.value is error
    assert all(x.closes==1 for x in c.made)


async def test_construction_close_failure_does_not_hide_original(construction,candidate):
    c=construction;c.controls.stage='agent';c.controls.close_error=True
    with pytest.raises(RuntimeError) as raised:await c.module.build_agent(candidate,'Fixed chat prompt',[])
    assert raised.value is c.controls.error
    assert all(x.closes==1 for x in c.made)


@pytest.mark.parametrize('stage',['sync_client','async_client','sdk'])
async def test_owned_client_construction_failure(construction,candidate,stage):
    c=construction;c.controls.stage=stage
    if stage=='sdk':candidate['model_provider']='openrouter'
    with pytest.raises(RuntimeError) as raised:await c.module.build_agent(candidate,'Fixed chat prompt',[])
    assert raised.value is c.controls.error and all(client.closes==1 for client in c.made)


async def test_deepseek_uses_low_reasoning_and_owned_http_clients(construction,candidate):
    candidate.update(model_provider='openai',model='deepseek-flash',
                     base_url='https://api.deepseek.com',reasoning_effort='low',
                     use_responses_api=True)
    agent,clients=await construction.module.build_agent(candidate,'Fixed chat prompt',[])
    assert agent is construction.graph
    options=construction.calls[0]
    assert options['model_provider']=='openai' and options['model']=='deepseek-flash'
    assert options['base_url']=='https://api.deepseek.com'
    assert options['reasoning_effort']=='low' and options['use_responses_api'] is True
    assert options['http_client'] is clients[0] and options['http_async_client'] is clients[1]
    for client in clients:
        if hasattr(client,'aclose'):await client.aclose()
        else:client.close()


async def test_chat_retrieval_tools_have_independent_run_limits(construction,candidate,monkeypatch):
    captured=[]
    def make_agent(**kwargs):
        captured.append(kwargs)
        return construction.graph
    monkeypatch.setattr(construction.module,'create_agent',make_agent)
    names=('search_information','get_task_history','get_meeting_summary')
    tools=[SimpleNamespace(name=name) for name in names]
    _,clients=await construction.module.build_agent(candidate,'Fixed chat prompt',tools)
    limits=captured[0]['middleware']
    assert {limit.tool_name:limit.run_limit for limit in limits}==dict.fromkeys(names,10)
    assert all(limit.exit_behavior=='continue' for limit in limits)
    for client in clients:
        if hasattr(client,'aclose'):await client.aclose()
        else:client.close()

    _,clients=await construction.module.build_agent(candidate,'Fixed summary prompt',
                                                    [SimpleNamespace(name='summary_submission')])
    assert captured[1]['middleware']==[]
    for client in clients:
        if hasattr(client,'aclose'):await client.aclose()
        else:client.close()
