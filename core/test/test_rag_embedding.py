"""Batching, native-output validation, and cancellation ownership on the one inference slot."""
import asyncio
from threading import Event
from unittest.mock import Mock

import pytest

from rag_support import function, load, resources, tokenizer, vector

pytestmark=pytest.mark.rag


@pytest.mark.parametrize('size,expected',[(0,[]),(1,[1]),(4,[4]),(5,[4,1]),(9,[4,4,1])])
async def test_embedding_batch_four_order_and_empty_fast_path(monkeypatch,size,expected):
    module=load('embedding');calls=[]
    def encode(model,texts):
        calls.append(list(texts))
        return [vector(int(text)) for text in texts]
    monkeypatch.setattr(module,'_embed_batch',encode)
    shared=resources(session=object(),tokenizer=tokenizer())
    result=await function(module,'embed_texts')(shared,[str(i) for i in range(size)])
    assert [len(batch) for batch in calls]==expected
    assert result==[vector(i) for i in range(size)]
    assert not shared['inference_lock'].locked()


async def test_all_callers_share_one_active_inference_slot(monkeypatch):
    module=load('embedding');entered=Event();release=Event();active=0;peak=0;calls=[]
    def encode(model,texts):
        nonlocal active,peak
        active+=1;peak=max(peak,active);calls.append(tuple(texts));entered.set()
        assert release.wait(2)
        active-=1
        return [vector() for _ in texts]
    monkeypatch.setattr(module,'_embed_batch',encode)
    shared=resources(session=object(),tokenizer=tokenizer())
    tasks=[asyncio.create_task(module.embed_texts(shared,['query'])) for _ in range(4)]
    try:
        assert await asyncio.to_thread(entered.wait,2)
        await asyncio.sleep(0)
        assert shared['inference_lock'].locked() and len(calls)==1
        release.set()
        assert all(len(result)==1 for result in await asyncio.gather(*tasks))
        assert peak==1
    finally:
        release.set()
        for task in tasks:
            if not task.done():task.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)


async def test_cancellation_keeps_native_slot_until_real_completion(monkeypatch):
    module=load('embedding');entered=Event();release=Event();calls=[]
    def encode(model,texts):
        calls.append(tuple(texts));entered.set();assert release.wait(2)
        return [vector() for _ in texts]
    monkeypatch.setattr(module,'_embed_batch',encode)
    shared=resources(session=object(),tokenizer=tokenizer())
    first=asyncio.create_task(module.embed_texts(shared,['first']*9))
    second=None
    try:
        assert await asyncio.to_thread(entered.wait,2)
        first.cancel();await asyncio.sleep(0)
        second=asyncio.create_task(module.embed_texts(shared,['second']))
        await asyncio.sleep(0)
        assert not first.done() and len(calls)==1 and shared['inference_lock'].locked()
        release.set()
        with pytest.raises(asyncio.CancelledError):await first
        assert len(await second)==1 and len(calls)==2
    finally:
        release.set()
        for task in [first,second]:
            if task is not None and not task.done():task.cancel()
        await asyncio.gather(*[t for t in [first,second] if t is not None],return_exceptions=True)


async def test_failed_batch_releases_slot_and_does_not_attempt_remaining(monkeypatch):
    module=load('embedding');encode=Mock(side_effect=RuntimeError('synthetic inference failure'))
    monkeypatch.setattr(module,'_embed_batch',encode)
    shared=resources(session=object(),tokenizer=tokenizer())
    with pytest.raises(RuntimeError):await function(module,'embed_texts')(shared,['text']*9)
    assert encode.call_count==1 and not shared['inference_lock'].locked()


@pytest.mark.parametrize('mode',['tokens','pooled'])
def test_native_batch_cls_pooling_and_unit_normalization(mode):
    np=pytest.importorskip('numpy',reason='User-provisioned numerical dependency required')
    module=load('embedding');feeds=[]
    class Session:
        def get_inputs(self):
            from types import SimpleNamespace
            return [SimpleNamespace(name=name,type='tensor(int64)') for name in ['input_ids','attention_mask','token_type_ids']]
        def get_outputs(self):
            from types import SimpleNamespace
            return [SimpleNamespace(name='last_hidden_state',type='tensor(float)',shape=['batch','sequence',384])]
        def run(self,outputs,inputs):
            feeds.append(inputs)
            batch,length=inputs['input_ids'].shape
            value=np.zeros((batch,length,384),dtype=np.float32)
            value[:,:,1]=7
            value[:,0,0]=3;value[:,0,1]=4
            return [value if mode=='tokens' else value[:,0,:]]
    result=function(module,'_embed_batch')(resources(session=Session(),tokenizer=tokenizer()),['one','two words'])
    assert np.asarray(result).shape==(2,384)
    assert np.allclose(np.asarray(result)[:,:2],[[.6,.8],[.6,.8]])
    assert np.allclose(np.linalg.norm(result,axis=1),1)
    assert feeds and feeds[0]['input_ids'].dtype==np.int64
    assert feeds[0]['input_ids'].shape[1]<=512


@pytest.mark.parametrize('bad',['nan','infinity','zero','wrong-width','wrong-batch'])
def test_native_batch_rejects_invalid_model_vectors(bad):
    np=pytest.importorskip('numpy',reason='User-provisioned numerical dependency required')
    module=load('embedding')
    from types import SimpleNamespace
    value=np.ones((1,384),dtype=np.float32)
    if bad=='nan':value[0,0]=np.nan
    if bad=='infinity':value[0,0]=np.inf
    if bad=='zero':value[:]=0
    if bad=='wrong-width':value=np.ones((1,383),dtype=np.float32)
    if bad=='wrong-batch':value=np.ones((2,384),dtype=np.float32)
    session=SimpleNamespace(get_inputs=lambda:[SimpleNamespace(name=n,type='tensor(int64)') for n in ['input_ids','attention_mask','token_type_ids']],get_outputs=lambda:[SimpleNamespace(name='output',type='tensor(float)',shape=list(value.shape))],run=lambda *args:[value])
    with pytest.raises((ValueError,RuntimeError)):
        function(module,'_embed_batch')(resources(session=session,tokenizer=tokenizer()),['one'])


@pytest.mark.parametrize('words',[510,511])
def test_model_hard_limit_counts_special_tokens_without_truncation(words):
    np=pytest.importorskip('numpy',reason='User-provisioned numerical dependency required')
    module=load('embedding')
    from types import SimpleNamespace
    run=Mock(return_value=[np.ones((1,384),dtype=np.float32)])
    session=SimpleNamespace(get_inputs=lambda:[SimpleNamespace(name=n,type='tensor(int64)') for n in ['input_ids','attention_mask','token_type_ids']],get_outputs=lambda:[SimpleNamespace(name='output',type='tensor(float)',shape=[1,384])],run=run)
    call=lambda:function(module,'_embed_batch')(resources(session=session,tokenizer=tokenizer()),[' '.join(['word']*words)])
    if words==510:assert len(call())==1
    else:
        with pytest.raises((ValueError,RuntimeError)):call()
        run.assert_not_called()


def test_local_model_loader_does_not_download_missing_artifacts(tmp_path):
    with pytest.raises((OSError,ValueError,RuntimeError)):
        function(load('embedding'),'load_embedding_model')(tmp_path/'absent')


@pytest.mark.integration
async def test_existing_shield_returns_value_none_and_propagates_error():
    shield=function(load('utils.common.guards'),'shield_operation')
    assert await shield(lambda:42)==42
    assert await shield(lambda:None) is None
    error=RuntimeError('synthetic blocking failure')
    def fail():raise error
    with pytest.raises(RuntimeError) as caught:await shield(fail)
    assert caught.value is error


@pytest.mark.parametrize('defect',[None,'width','input-name','session'])
def test_model_loader_validates_local_artifact_session_contract(tmp_path,monkeypatch,defect):
    onnxruntime=pytest.importorskip('onnxruntime',reason='User-provisioned ONNX Runtime required')
    module=load('embedding')
    from types import SimpleNamespace
    native=tokenizer();native.enable_truncation(max_length=8);native.enable_padding(length=8)
    native.save(str(tmp_path/'tokenizer.json'))
    (tmp_path/'model.onnx').write_bytes(b'synthetic model boundary')
    model=SimpleNamespace(
        get_inputs=lambda:[SimpleNamespace(name=name,type='tensor(int64)',shape=['batch','sequence']) for name in (['unexpected'] if defect=='input-name' else ['input_ids','attention_mask','token_type_ids'])],
        get_outputs=lambda:[SimpleNamespace(name='last_hidden_state',type='tensor(float)',shape=['batch','sequence',383 if defect=='width' else 384])])
    session=Mock(return_value=model,side_effect=RuntimeError('synthetic session load') if defect=='session' else None)
    monkeypatch.setattr(onnxruntime,'InferenceSession',session)
    if defect is None:
        result=function(module,'load_embedding_model')(tmp_path)
        assert result['session'] is model and result['tokenizer'] is not None
        assert result['tokenizer'].truncation is None and result['tokenizer'].padding is None
    else:
        with pytest.raises((ValueError,RuntimeError,OSError)):
            function(module,'load_embedding_model')(tmp_path)


@pytest.mark.integration
async def test_user_provisioned_real_onnx_model_is_offline_normalized_and_repeatable():
    import os
    from pathlib import Path
    np=pytest.importorskip('numpy',reason='User-provisioned NumPy required')
    pytest.importorskip('onnxruntime',reason='User-provisioned ONNX Runtime required')
    directory=os.environ.get('EMBEDDING_MODEL_DIRECTORY')
    if not directory:pytest.skip('Requires user-provisioned local EMBEDDING_MODEL_DIRECTORY; never downloads')
    directory=Path(__file__).resolve().parents[1]/directory
    module=load('embedding');model=function(module,'load_embedding_model')(directory)
    model['inference_lock']=asyncio.Lock()
    texts=['Confirm the release owners.','A different topic about gardening.','Confirm the release owners.']
    result=np.asarray(await function(module,'embed_texts')(model,texts))
    assert result.shape==(3,384) and np.isfinite(result).all()
    assert np.allclose(np.linalg.norm(result,axis=1),1,atol=1e-5)
    assert np.allclose(result[0],result[2],atol=1e-6)
    assert not np.allclose(result[0],result[1])


async def test_cancelled_waiter_does_not_release_another_inference_owner(monkeypatch):
    module=load('embedding');encode=Mock(return_value=[vector()])
    monkeypatch.setattr(module,'_embed_batch',encode)
    shared=resources(session=object(),tokenizer=tokenizer())
    await shared['inference_lock'].acquire()
    task=asyncio.create_task(function(module,'embed_texts')(shared,['waiting']))
    try:
        await asyncio.sleep(0);task.cancel()
        with pytest.raises(asyncio.CancelledError):await task
        assert shared['inference_lock'].locked()
        encode.assert_not_called()
    finally:
        shared['inference_lock'].release()
        if not task.done():task.cancel()
        await asyncio.gather(task,return_exceptions=True)


@pytest.mark.parametrize('texts',[[],['query']])
async def test_absent_model_is_only_required_for_nonempty_input(texts):
    module=load('embedding')
    if texts:
        with pytest.raises((ValueError,RuntimeError)):
            await function(module,'embed_texts')(resources(),texts)
    else:assert await function(module,'embed_texts')(resources(),[])==[]
