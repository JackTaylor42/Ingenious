"""Provider contracts for planned registration and manual retrieval; no real HTTP."""
import asyncio
from datetime import UTC, datetime, timedelta
from urllib.parse import quote

import httpx
import pytest
from fastapi import HTTPException

from zoom_support import NOW, freeze, function, load

NUMBER=98765432101
API=12345678901
HOST='connected-host'


def scheduled(**changes):
    return dict(id=NUMBER,topic='Zoom title',type=2,start_time=(NOW+timedelta(days=1)).isoformat(),
                host_id=HOST,join_url='https://example.invalid/fresh') | changes


def session(uuid='actual',**changes):
    return dict(uuid=uuid,id=NUMBER,host_id=HOST,start_time=(NOW-timedelta(hours=2)).isoformat(),
                end_time=(NOW-timedelta(hours=1)).isoformat()) | changes


def instant(value):
    return datetime.fromisoformat(value.replace('Z','+00:00')) if isinstance(value,str) else value


RESOURCES=[
    pytest.param(9,'load_zoom_meeting_candidates',(NUMBER,),'/users/me/meetings',
                 'Unable to retrieve Zoom meeting.',marks=pytest.mark.zoom(9)),
    pytest.param(9,'load_zoom_registration_meeting',(HOST,NUMBER,NUMBER,None),'/meetings/',
                 'Unable to retrieve Zoom meeting.',marks=pytest.mark.zoom(9)),
    pytest.param(9,'load_zoom_registration_meeting',(HOST,NUMBER,NUMBER,'occ'),'/meetings/',
                 'Unable to retrieve Zoom meeting.',marks=pytest.mark.zoom(9),id='occurrence'),
    pytest.param(10,'load_zoom_past_session',('actual',),'/past_meetings/',
                 'Unable to retrieve Zoom session.',marks=pytest.mark.zoom(10)),
    pytest.param(10,'load_zoom_past_sessions',(HOST,NUMBER),'/instances',
                 'Unable to list Zoom sessions.',marks=pytest.mark.zoom(10)),
    pytest.param(11,'load_zoom_meeting_summary',('actual',),'/meeting_summary',
                 'Unable to retrieve Zoom summary.',marks=pytest.mark.zoom(11)),
]


@pytest.mark.parametrize('stage,name,args,path,detail',RESOURCES)
@pytest.mark.parametrize('failure',[401,400,403,404,429,500,'json','root','timeout','transport','cancel'])
async def test_resource_errors_use_http_status_and_step_only(stage,name,args,path,detail,failure,canary,caplog):
    module=load('utils.zoom.zoom');call=function(module,name);calls=[]
    def respond(request):
        calls.append(request)
        assert request.method=='GET' and request.headers['authorization']=='Bearer '+canary
        assert path in request.url.path
        if failure=='cancel':raise asyncio.CancelledError()
        if failure=='timeout':raise httpx.ReadTimeout(canary,request=request)
        if failure=='transport':raise httpx.ConnectError(canary,request=request)
        if failure=='json':return httpx.Response(200,text=canary)
        if failure=='root':return httpx.Response(200,json=[])
        # Provider codes/messages deliberately disagree with HTTP classification.
        return httpx.Response(failure,json={'code':124 if failure!=401 else 99999,'message':canary})
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        if failure=='cancel':
            with pytest.raises(asyncio.CancelledError):await call(client,canary,*args)
        else:
            expected=403 if failure==401 else 504 if failure=='timeout' else 502
            explanation='Zoom authorization required.' if expected==403 else 'Zoom request timed out.' if expected==504 else detail
            if failure==404 and name in ('load_zoom_registration_meeting','load_zoom_past_session'):
                expected,explanation=422,'Zoom meeting is unavailable.'
            if failure in (400,404) and name=='load_zoom_registration_meeting' and args[-1] is not None:
                expected,explanation=422,'Zoom meeting is unavailable.'
            if failure==404 and name=='load_zoom_meeting_summary':
                expected,explanation=422,'Zoom summary is unavailable.'
            with pytest.raises(HTTPException) as error:await call(client,canary,*args)
            assert (error.value.status_code,error.value.detail)==(expected,explanation)
            assert canary not in str(error.value.detail)
    assert len(calls)==1 and canary not in caplog.text


@pytest.mark.zoom(9)
async def test_candidates_paginate_match_pmi_expand_series_once_and_sort(monkeypatch,canary):
    module=load('utils.zoom.zoom');call=function(module,'load_zoom_meeting_candidates');freeze(monkeypatch,module)
    calls=[]
    def respond(request):
        calls.append(request)
        assert request.headers['authorization']=='Bearer '+canary
        if request.url.path.endswith('/users/me/meetings'):
            assert request.url.params['type']=='scheduled'
            if not request.url.params.get('next_page_token'):
                return httpx.Response(200,json={'meetings':[
                    scheduled(id=API,pmi=NUMBER,type=8),scheduled(id=API,pmi=NUMBER,type=8),
                    scheduled(id=NUMBER,pmi=55555555555),scheduled(type=1),scheduled(type=3),
                    scheduled(start_time=NOW.isoformat()),scheduled(start_time=None)],
                    'next_page_token':'second'})
            assert request.url.params['next_page_token']=='second'
            return httpx.Response(200,json={'meetings':[scheduled()], 'next_page_token':''})
        assert request.url.path==f'/v2/meetings/{API}'
        return httpx.Response(200,json=scheduled(id=API,pmi=NUMBER,type=8,occurrences=[
            {'occurrence_id':'opaque-02','start_time':(NOW+timedelta(days=2)).isoformat(),'status':'available'},
            {'occurrence_id':'deleted','start_time':(NOW+timedelta(days=3)).isoformat(),'status':'deleted'},
            {'occurrence_id':'past','start_time':(NOW-timedelta(days=1)).isoformat(),'status':'available'}]))
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        result=await call(client,canary,NUMBER)
    assert len(result)==2 and len(calls)==3
    assert [row['occurrence_id'] for row in result]==[None,'opaque-02']
    assert [row['api_meeting_id'] for row in result]==[NUMBER,API]
    assert all(set(row)=={'title','start_time','zoom_number','api_meeting_id','occurrence_id'} for row in result)
    assert all(row['zoom_number']==NUMBER and row['title']=='Zoom title' for row in result)
    assert instant(result[0]['start_time'])<instant(result[1]['start_time'])


@pytest.mark.zoom(9)
@pytest.mark.parametrize('payload',[{'meetings':[]},{'meetings':[scheduled(id=11111111111)]}])
async def test_no_candidate_returns_empty_helper_result(payload,canary):
    call=function(load('utils.zoom.zoom'),'load_zoom_meeting_candidates')
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json=payload))) as client:
        assert await call(client,canary,NUMBER)==[]


@pytest.mark.zoom(9)
async def test_failed_required_recurring_expansion_does_not_return_partial_success(canary):
    call=function(load('utils.zoom.zoom'),'load_zoom_meeting_candidates')
    def respond(request):
        if request.url.path.endswith('/users/me/meetings'):
            return httpx.Response(200,json={'meetings':[scheduled(),scheduled(type=8,id=API,pmi=NUMBER)]})
        return httpx.Response(500,json={})
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        with pytest.raises(HTTPException) as error:await call(client,canary,NUMBER)
    assert error.value.status_code==502


@pytest.mark.zoom(9)
@pytest.mark.parametrize('pmi',[False,True])
@pytest.mark.parametrize('occurrence',[None,'opaque-occurrence'])
async def test_direct_registration_accepts_fresh_pmi_and_occurrence_without_echo(monkeypatch,canary,pmi,occurrence):
    module=load('utils.zoom.zoom');call=function(module,'load_zoom_registration_meeting');freeze(monkeypatch,module)
    api=API if pmi else NUMBER;calls=[]
    def respond(request):
        calls.append(request)
        assert request.url.path==f'/v2/meetings/{api}'
        assert dict(request.url.params)==({'occurrence_id':occurrence} if occurrence else {})
        return httpx.Response(200,json=scheduled(id=api,**({'pmi':NUMBER} if pmi else {})))
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        result=await call(client,canary,HOST,NUMBER,api,occurrence)
    assert instant(result['scheduled_time'])==NOW+timedelta(days=1)
    assert result['join_url']=='https://example.invalid/fresh' and len(calls)==1


@pytest.mark.zoom(9)
@pytest.mark.parametrize('change',[
    {'id':11111111111},{'host_id':'other'},{'pmi':11111111111},
    {'start_time':None},{'start_time':NOW.isoformat()},{'type':1},{'type':3},
    {'occurrences':[]},{'occurrences':[{'occurrence_id':'one'}]},
])
async def test_registration_rejects_mismatch_past_unscheduled_or_unselected_occurrence(monkeypatch,change,canary):
    module=load('utils.zoom.zoom');call=function(module,'load_zoom_registration_meeting');freeze(monkeypatch,module)
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json=scheduled(**change)))) as client:
        with pytest.raises(HTTPException) as error:await call(client,canary,HOST,NUMBER,NUMBER,None)
    assert error.value.status_code==422


@pytest.mark.zoom(10)
@pytest.mark.parametrize('uuid',['actual+session==','/actual+session==','actual//session=='])
async def test_past_details_encode_actual_uuid_and_preserve_identity(uuid,canary):
    call=function(load('utils.zoom.zoom'),'load_zoom_past_session')
    def respond(request):
        encoded=quote(uuid,safe='')
        if uuid.startswith('/') or '//' in uuid:encoded=quote(encoded,safe='')
        assert request.url.raw_path.decode()==f'/v2/past_meetings/{encoded}'
        return httpx.Response(200,json=session(uuid))
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        result=await call(client,canary,uuid)
    assert result['uuid']==uuid and result['id']==NUMBER and result['host_id']==HOST
    assert instant(result['start_time'])<instant(result['end_time'])


@pytest.mark.zoom(10)
@pytest.mark.parametrize('missing',['uuid','id','host_id','start_time','end_time'])
async def test_past_details_reject_unusable_success(missing,canary):
    call=function(load('utils.zoom.zoom'),'load_zoom_past_session');payload=session();payload.pop(missing)
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json=payload))) as client:
        with pytest.raises(HTTPException) as error:await call(client,canary,'actual')
    assert error.value.status_code==502


@pytest.mark.zoom(10)
@pytest.mark.parametrize('now',[NOW,datetime(2026,3,31,12,tzinfo=UTC),datetime(2028,3,31,12,tzinfo=UTC),datetime(2026,1,31,12,tzinfo=UTC)])
async def test_past_listing_clamps_month_filters_before_details_and_checks_host_number(monkeypatch,now,canary):
    module=load('utils.zoom.zoom');call=function(module,'load_zoom_past_sessions')
    class Clock(datetime):
        @classmethod
        def now(cls,tz=None):return now
    monkeypatch.setattr(module,'datetime',Clock)
    start=(now.replace(year=2026,month=10) if now==NOW else now.replace(year=2025,month=12) if now.month==1
           else now.replace(month=2,day=29 if now.year==2028 else 28))
    times={'first':start,'second':now-timedelta(hours=1),'old':start-timedelta(seconds=1),
           'future':now+timedelta(seconds=1),'wrong-host':now-timedelta(days=1),'wrong-number':now-timedelta(days=1)}
    calls=[]
    def respond(request):
        calls.append(request)
        if request.url.path.endswith('/instances'):
            assert request.url.params['from']==start.date().isoformat()
            assert request.url.params['to']==now.date().isoformat()
            return httpx.Response(200,json={'meetings':[{'uuid':key,'start_time':value.isoformat()} for key,value in times.items()]})
        key=request.url.path.rsplit('/',1)[-1]
        assert key not in ('old','future')
        return httpx.Response(200,json=session(key,start_time=times[key].isoformat(),
            end_time=(times[key]+timedelta(minutes=30)).isoformat(),
            host_id='other' if key=='wrong-host' else HOST,id=1 if key=='wrong-number' else NUMBER))
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        result=await call(client,canary,HOST,NUMBER)
    assert [row['uuid'] for row in result]==['first','second']
    assert all(set(row)=={'uuid','start_time','end_time'} for row in result)
    assert len(calls)==5


@pytest.mark.zoom(10)
async def test_empty_instances_are_valid_without_detail_calls(canary):
    call=function(load('utils.zoom.zoom'),'load_zoom_past_sessions');calls=[]
    def respond(request):
        calls.append(request)
        return httpx.Response(200,json={'meetings':[]})
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        assert await call(client,canary,HOST,NUMBER)==[]
    assert len(calls)==1


@pytest.mark.zoom(10)
async def test_failed_session_detail_does_not_return_partial_list(monkeypatch,canary):
    module=load('utils.zoom.zoom');call=function(module,'load_zoom_past_sessions');freeze(monkeypatch,module)
    def respond(request):
        if request.url.path.endswith('/instances'):
            return httpx.Response(200,json={'meetings':[{'uuid':'bad','start_time':NOW.isoformat()}]})
        return httpx.Response(500,json={})
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        with pytest.raises(HTTPException) as error:await call(client,canary,HOST,NUMBER)
    assert error.value.status_code==502


@pytest.mark.zoom(11)
@pytest.mark.parametrize('uuid',['actual+session==','/actual//session=='])
@pytest.mark.parametrize('content',['# Summary\nOriginal text',None,''])
async def test_summary_preserves_content_for_handler_validation(uuid,content,canary):
    call=function(load('utils.zoom.zoom'),'load_zoom_meeting_summary')
    payload={'meeting_uuid':uuid,'summary_content':content}
    def respond(request):
        encoded=quote(uuid,safe='')
        if uuid.startswith('/') or '//' in uuid:encoded=quote(encoded,safe='')
        assert request.url.raw_path.decode()==f'/v2/meetings/{encoded}/meeting_summary'
        return httpx.Response(200,json=payload)
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        assert await call(client,canary,uuid)==payload


@pytest.mark.zoom(11)
async def test_summary_rejects_another_session_uuid(canary):
    call=function(load('utils.zoom.zoom'),'load_zoom_meeting_summary')
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json={'meeting_uuid':'other','summary_content':'text'}))) as client:
        with pytest.raises(HTTPException) as error:await call(client,canary,'actual')
    assert error.value.status_code==502


@pytest.mark.zoom(9)
@pytest.mark.parametrize('payload',[{}, {'meetings':{}}, {'meetings':[None]}, {'meetings':[],'next_page_token':7}])
async def test_unusable_scheduled_list_is_controlled(payload,canary):
    call=function(load('utils.zoom.zoom'),'load_zoom_meeting_candidates')
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json=payload))) as client:
        with pytest.raises(HTTPException) as error:await call(client,canary,NUMBER)
    assert (error.value.status_code,error.value.detail)==(502,'Unable to retrieve Zoom meeting.')


@pytest.mark.zoom(9)
@pytest.mark.parametrize('occurrences',[None,[None]])
async def test_unusable_required_expansion_is_controlled(occurrences,canary):
    call=function(load('utils.zoom.zoom'),'load_zoom_meeting_candidates')
    def respond(request):
        payload=({'meetings':[scheduled(type=8)]} if request.url.path.endswith('/users/me/meetings')
                 else scheduled(type=8,occurrences=occurrences))
        return httpx.Response(200,json=payload)
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        with pytest.raises(HTTPException) as error:await call(client,canary,NUMBER)
    assert error.value.status_code==502


@pytest.mark.zoom(9)
async def test_candidates_only_offer_available_occurrences(monkeypatch,canary):
    module=load('utils.zoom.zoom');freeze(monkeypatch,module)
    def respond(request):
        if request.url.path.endswith('/users/me/meetings'):
            return httpx.Response(200,json={'meetings':[scheduled(type=8)]})
        return httpx.Response(200,json=scheduled(type=8,occurrences=[
            dict(occurrence_id=status,start_time=(NOW+timedelta(days=1)).isoformat(),status=status)
            for status in ['available','deleted','unavailable',None]]))
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        result=await module.load_zoom_meeting_candidates(client,canary,NUMBER)
    assert [row['occurrence_id'] for row in result]==['available']


@pytest.mark.zoom(9)
@pytest.mark.parametrize('join_url',[None,'','  ',False])
async def test_registration_without_usable_join_link_is_controlled(monkeypatch,canary,join_url):
    module=load('utils.zoom.zoom');freeze(monkeypatch,module)
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json=scheduled(join_url=join_url)))) as client:
        with pytest.raises(HTTPException) as error:await module.load_zoom_registration_meeting(client,canary,HOST,NUMBER,NUMBER)
    assert (error.value.status_code,error.value.detail)==(502,'Unable to retrieve Zoom meeting.')


@pytest.mark.zoom(10)
@pytest.mark.parametrize('payload',[{}, {'meetings':{}}, {'meetings':[None]}, {'meetings':[{'uuid':'actual','start_time':'invalid'}]}])
async def test_unusable_instance_list_is_controlled(canary,payload):
    call=function(load('utils.zoom.zoom'),'load_zoom_past_sessions')
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json=payload))) as client:
        with pytest.raises(HTTPException) as error:await call(client,canary,HOST,NUMBER)
    assert (error.value.status_code,error.value.detail)==(502,'Unable to list Zoom sessions.')


@pytest.mark.zoom(10)
@pytest.mark.parametrize('start_time',['invalid','2026-11-06T12:00:00'])
async def test_session_requires_valid_timezone_aware_times(canary,start_time):
    call=function(load('utils.zoom.zoom'),'load_zoom_past_session')
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json=session(start_time=start_time)))) as client:
        with pytest.raises(HTTPException) as error:await call(client,canary,'actual')
    assert error.value.status_code==502


@pytest.mark.zoom(10)
async def test_session_normalizes_documented_decimal_string_number(canary):
    call=function(load('utils.zoom.zoom'),'load_zoom_past_session')
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json=session(id=str(NUMBER))))) as client:
        assert (await call(client,canary,'actual'))['id']==NUMBER
