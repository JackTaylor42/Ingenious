import copy
import math
from pathlib import Path
from unittest.mock import Mock

import pytest

from support import bind


def config(tmp_path, candidate, text=None):
    path = tmp_path/'runners.toml'
    values = {k:v for k,v in candidate.items() if k!='api_key'}
    import json
    path.write_text(text if text is not None else '[[runners]]\n'+'\n'.join(
        f'{k} = {json.dumps(v)}' for k,v in values.items()))
    return path


@pytest.mark.parametrize('provider',['cerebras','groq','mistralai','nvidia','openrouter','custom_provider'])
def test_load_active_native_configuration(modules, candidate, tmp_path, monkeypatch, provider, caplog):
    module = modules('runners')
    candidate['model_provider'] = provider
    if provider=='nvidia':
        candidate.pop('max_retries'); candidate['max_completion_tokens']=candidate.pop('max_tokens')
    monkeypatch.setenv(candidate['api_key_env'],candidate['api_key'])
    result = module.load_runners(config(tmp_path,candidate))
    assert isinstance(result,list) and len(result)==1
    assert result[0] == candidate
    assert module.load_runners(config(tmp_path,candidate), reasoning_effort='high') == [candidate]
    assert candidate['api_key'] not in caplog.text


@pytest.mark.parametrize('field,value',[('weight',True),('weight',-0.1),('weight',1.1),
    ('weight','0.1'),('weight',float('inf')),('weight',float('nan')),
    ('model',''),('model',9),('model_provider',''),
    ('api_key_env',''),('max_tokens',0),('max_tokens',-1),('max_tokens',True),('max_tokens',1.5),
    ('max_retries',-1),('max_retries',False),('max_retries',1.5),
    ('base_url','https://invalid.test'),('client','x'),('unexpected','x'),('api_key','raw')])
def test_load_rejects_bad_fields(modules,candidate,tmp_path,monkeypatch,field,value):
    monkeypatch.setenv(candidate['api_key_env'],candidate['api_key'])
    values = {k:v for k,v in candidate.items() if k!='api_key'}
    values[field]=value
    import json
    def literal(x):
        return 'nan' if isinstance(x,float) and math.isnan(x) else 'inf' if x==float('inf') else json.dumps(x)
    text='[[runners]]\n'+'\n'.join(f'{k} = {literal(v)}' for k,v in values.items())
    with pytest.raises(Exception):
        modules('runners').load_runners(config(tmp_path,candidate,text))


# Administrators may change token budgets and native retries without a code change.
@pytest.mark.parametrize('provider',['groq','nvidia','custom_provider'])
@pytest.mark.parametrize('tokens',[1,4096,8192])
def test_load_preserves_configured_limits(modules,candidate,tmp_path,monkeypatch,provider,tokens):
    candidate.update(model_provider=provider,max_tokens=tokens,max_retries=3)
    if provider=='nvidia':
        candidate.pop('max_retries');candidate['max_completion_tokens']=candidate.pop('max_tokens')
    # Loading verifies configuration shape without constructing a provider.
    monkeypatch.setenv(candidate['api_key_env'],candidate['api_key'])
    assert modules('runners').load_runners(config(tmp_path,candidate))==[candidate]


@pytest.mark.parametrize('text',['', 'runners = []','runners = 3','runners = [3]',
    'runners = [','[[runners]]\nmodel="x"'])
def test_load_rejects_structure(modules,tmp_path,candidate,text):
    with pytest.raises(Exception):
        modules('runners').load_runners(config(tmp_path,candidate,text))


@pytest.mark.parametrize('key_value',[None,''])
def test_load_no_active_runners_fails(modules,tmp_path,candidate,monkeypatch,key_value):
    monkeypatch.delenv(candidate['api_key_env'],raising=False)
    if key_value is not None:monkeypatch.setenv(candidate['api_key_env'],key_value)
    with pytest.raises(Exception):modules('runners').load_runners(config(tmp_path,candidate))


def test_load_filters_missing_key_keeps_other_entries(modules,tmp_path,candidate,monkeypatch):
    monkeypatch.setenv(candidate['api_key_env'],candidate['api_key'])
    path=config(tmp_path,candidate)
    path.write_text(path.read_text()+ '\n' + path.read_text().replace('INGENIOUS_TEST_KEY','INGENIOUS_TEST_ABSENT'))
    monkeypatch.delenv('INGENIOUS_TEST_ABSENT',raising=False)
    assert len(modules('runners').load_runners(path))==1


def test_load_missing_file(modules,tmp_path):
    with pytest.raises(OSError):modules('runners').load_runners(tmp_path/'absent.toml')


def test_weighted_order_matches_scores_without_mutation(modules,candidate,monkeypatch):
    module=modules('runners')
    values=tuple(dict(candidate,model=str(i),weight=w) for i,w in enumerate([0,0.1,0.8,0.8]))
    before=copy.deepcopy(values)
    draws=[0.1,0.9,0.5,0.0]
    random=Mock(side_effect=draws*2)
    bind(monkeypatch,module,'random',random) if callable(getattr(module,'random',None)) else monkeypatch.setattr(module.random,'random',random)
    expected=[values[i] for i in sorted(range(4),key=lambda i:-math.log(1-draws[i])/max(values[i]['weight'],1e-9))]
    assert module.order_runners(values)==expected
    assert module.order_runners(values)==expected
    assert random.call_count==8 and values==before
    assert module.order_runners(())==[]


def test_single_entry_keeps_zero_weight(modules,candidate):
    candidate['weight']=0
    assert modules('runners').order_runners((candidate,))==[candidate]


@pytest.mark.parametrize('field',['model_provider','model','weight','api_key_env','max_tokens','max_retries'])
def test_load_rejects_each_missing_required_field(modules,candidate,tmp_path,monkeypatch,field):
    monkeypatch.setenv(candidate['api_key_env'],candidate['api_key'])
    candidate.pop(field)
    with pytest.raises(Exception):modules('runners').load_runners(config(tmp_path,candidate))


@pytest.mark.parametrize('extra',[{'max_tokens':4192},{'max_retries':0},{'max_completion_tokens':0}])
def test_nvidia_rejects_wrong_constructor_fields(modules,candidate,tmp_path,monkeypatch,extra):
    candidate['model_provider']='nvidia'
    candidate.pop('max_retries');candidate['max_completion_tokens']=candidate.pop('max_tokens')
    candidate.update(extra)
    monkeypatch.setenv(candidate['api_key_env'],candidate['api_key'])
    with pytest.raises(Exception):modules('runners').load_runners(config(tmp_path,candidate))


def test_deepseek_runner_loads_and_precedes_weighted_fallbacks(modules,candidate,tmp_path,monkeypatch):
    deepseek=dict(candidate,model_provider='openai',model='deepseek-flash',weight=0,
                  base_url='https://api.deepseek.com',use_responses_api=True)
    monkeypatch.setenv(candidate['api_key_env'],candidate['api_key'])
    module=modules('runners')
    path=config(tmp_path,deepseek)
    assert module.load_runners(path)==[dict(deepseek,reasoning_effort='low')]
    assert module.load_runners(path,reasoning_effort='high')==[dict(deepseek,reasoning_effort='high')]
    assert module.order_runners((candidate,dict(deepseek,reasoning_effort='high')))[0]['model']=='deepseek-flash'


@pytest.mark.parametrize('effort',[None,'none','medium','max',''])
def test_load_rejects_unsupported_reasoning_effort(modules,candidate,tmp_path,effort):
    with pytest.raises(ValueError, match='reasoning_effort'):
        modules('runners').load_runners(config(tmp_path,candidate),reasoning_effort=effort)
