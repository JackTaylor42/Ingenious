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
    pytest.param(9,'load_zoom_meeting_candidates',(HOST,NUMBER),'/meetings/',
                 'Error in retrieving Zoom meeting.',marks=pytest.mark.zoom(9)),
    pytest.param(9,'load_zoom_registration',(HOST,NUMBER,None),'/meetings/',
                 'Error in retrieving Zoom meeting.',marks=pytest.mark.zoom(9)),
    pytest.param(9,'load_zoom_registration',(HOST,NUMBER,'occ'),'/meetings/',
                 'Error in retrieving Zoom meeting.',marks=pytest.mark.zoom(9),id='occurrence'),
    pytest.param(10,'load_zoom_past_session',('actual',),'/past_meetings/',
                 'Error in retrieving Zoom session.',marks=pytest.mark.zoom(10)),
    pytest.param(10,'load_zoom_past_sessions',(HOST,NUMBER),'/instances',
                 'Error in listing Zoom sessions.',marks=pytest.mark.zoom(10)),
    pytest.param(11,'load_zoom_meeting_summary',('actual',),'/meeting_summary',
                 'Error retrieving Zoom summary.',marks=pytest.mark.zoom(11)),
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
            if failure==404 and name in ('load_zoom_meeting_candidates','load_zoom_registration','load_zoom_past_session'):
                expected,explanation=422,'Zoom meeting is unavailable.'
            if failure in (400,404) and name=='load_zoom_registration' and args[-1] is not None:
                expected,explanation=422,'Zoom meeting is unavailable.'
            if failure==404 and name=='load_zoom_meeting_summary':
                expected,explanation=422,'Zoom summary is unavailable.'
            with pytest.raises(HTTPException) as error:await call(client,canary,*args)
            assert (error.value.status_code,error.value.detail)==(expected,explanation)
            assert canary not in str(error.value.detail)
    assert len(calls)==1 and canary not in caplog.text


@pytest.mark.zoom(9)
async def test_candidates_direct_lookup_filters_occurrences_and_sorts(monkeypatch,canary):
    module=load('utils.zoom.zoom');freeze(monkeypatch,module)
    calls=[]
    def respond(request):
        calls.append(request)
        assert request.url.path==f'/v2/meetings/{NUMBER}'
        assert dict(request.url.params)=={'show_previous_occurrences':'true'}
        assert request.headers['authorization']=='Bearer '+canary
        return httpx.Response(200,json=scheduled(type=8,occurrences=[
            dict(occurrence_id='later',start_time=(NOW+timedelta(days=2)).isoformat(),status='available'),
            dict(occurrence_id='earlier',start_time=(NOW+timedelta(days=1)).isoformat(),status='available'),
            dict(occurrence_id='deleted',start_time=(NOW+timedelta(days=3)).isoformat(),status='deleted'),
            dict(occurrence_id='past',start_time=(NOW-timedelta(days=1)).isoformat(),status='available'),
        ]))
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        result=await module.load_zoom_meeting_candidates(client,canary,HOST,NUMBER)
    assert len(calls)==1 and [row['occurrence_id'] for row in result]==['past','earlier','later']
    assert all(set(row)=={'title','start_time','zoom_number','occurrence_id'} for row in result)
    assert all(row['zoom_number']==NUMBER and row['title']=='Zoom title' for row in result)


@pytest.mark.zoom(9)
@pytest.mark.parametrize('start_time',[None,'2026-09-30T23:59:59.999999+00:00'])
async def test_candidate_before_previous_month_returns_empty(monkeypatch,canary,start_time):
    module=load('utils.zoom.zoom');freeze(monkeypatch,module)
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json=scheduled(start_time=start_time)))) as client:
        assert await module.load_zoom_meeting_candidates(client,canary,HOST,NUMBER)==[]


@pytest.mark.zoom(9)
@pytest.mark.parametrize('occurrence',[None,'opaque-occurrence'])
async def test_direct_registration_uses_selected_occurrence(monkeypatch,canary,occurrence):
    module=load('utils.zoom.zoom');freeze(monkeypatch,module)
    calls=[]
    def respond(request):
        calls.append(request)
        assert request.url.path==f'/v2/meetings/{NUMBER}'
        assert dict(request.url.params)==({'show_previous_occurrences':'true'} | ({'occurrence_id':occurrence} if occurrence else {}))
        return httpx.Response(200,json=scheduled(type=8 if occurrence else 2))
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        result=await module.load_zoom_registration(client,canary,HOST,NUMBER,occurrence)
    assert result==dict(zoom_number=NUMBER,occurrence_id=occurrence,
                       scheduled_time=NOW+timedelta(days=1),join_url='https://example.invalid/fresh')
    assert len(calls)==1


@pytest.mark.zoom(9)
@pytest.mark.parametrize('change',[
    {'id':11111111111},{'host_id':'other'},{'settings':{'use_pmi':True}},
    {'start_time':None},{'start_time':'2026-09-30T23:59:59.999999+00:00'},{'type':1},{'type':3},
    {'occurrences':[]},{'occurrences':[{'occurrence_id':'one'}]},
])
async def test_registration_rejects_mismatch_past_unscheduled_or_unselected_occurrence(monkeypatch,change,canary):
    module=load('utils.zoom.zoom');freeze(monkeypatch,module)
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json=scheduled(**change)))) as client:
        with pytest.raises(HTTPException) as error:await module.load_zoom_registration(client,canary,HOST,NUMBER)
    assert error.value.status_code==422


@pytest.mark.zoom(9)
async def test_one_time_registration_rejects_occurrence(monkeypatch,canary):
    module=load('utils.zoom.zoom');freeze(monkeypatch,module)
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json=scheduled()))) as client:
        with pytest.raises(HTTPException) as error:await module.load_zoom_registration(client,canary,HOST,NUMBER,'occ')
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
    assert error.value.status_code==(422 if missing=='uuid' else 502)


@pytest.mark.zoom(10)
@pytest.mark.parametrize('now',[NOW,datetime(2026,3,31,12,tzinfo=UTC),datetime(2028,3,31,12,tzinfo=UTC),datetime(2026,1,31,12,tzinfo=UTC)])
async def test_past_listing_starts_previous_month_and_checks_host(monkeypatch,now,canary):
    module=load('utils.zoom.zoom');call=function(module,'load_zoom_past_sessions')
    class Clock(datetime):
        @classmethod
        def now(cls,tz=None):return now
    monkeypatch.setattr(module,'datetime',Clock)
    year,month=(now.year,now.month-1) if now.month>1 else (now.year-1,12)
    start=now.replace(year=year,month=month,day=1,hour=0,minute=0,second=0,microsecond=0)
    times={'first':start,'second':now-timedelta(hours=1),'old':start-timedelta(seconds=1),
           'future':now+timedelta(seconds=1),'wrong-host':now-timedelta(days=1)}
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
            host_id='other' if key=='wrong-host' else HOST))
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        result=await call(client,canary,HOST,NUMBER)
    assert [row['uuid'] for row in result]==['first','second']
    assert all(set(row)=={'uuid','start_time','end_time'} for row in result)
    assert len(calls)==4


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
@pytest.mark.parametrize('payload,status',[({},422),(None,502),([],502),({'settings':[]},502)])
async def test_unusable_direct_meeting_is_controlled(payload,status,canary):
    module=load('utils.zoom.zoom')
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json=payload))) as client:
        with pytest.raises(HTTPException) as error:await module.load_zoom_meeting_candidates(client,canary,HOST,NUMBER)
    assert error.value.status_code==status


@pytest.mark.zoom(9)
@pytest.mark.parametrize('occurrences',[None,[None]])
async def test_unusable_occurrences_are_controlled(occurrences,canary):
    module=load('utils.zoom.zoom')
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json=scheduled(type=8,occurrences=occurrences)))) as client:
        with pytest.raises(HTTPException) as error:await module.load_zoom_meeting_candidates(client,canary,HOST,NUMBER)
    assert error.value.status_code==502


@pytest.mark.zoom(9)
async def test_candidates_only_offer_available_occurrences(monkeypatch,canary):
    module=load('utils.zoom.zoom');freeze(monkeypatch,module)
    payload=scheduled(type=8,occurrences=[
        dict(occurrence_id=str(status),start_time=(NOW+timedelta(days=1)).isoformat(),status=status)
        for status in ['available','deleted','unavailable',None]])
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json=payload))) as client:
        result=await module.load_zoom_meeting_candidates(client,canary,HOST,NUMBER)
    assert [row['occurrence_id'] for row in result]==['available']


@pytest.mark.zoom(9)
@pytest.mark.parametrize('join_url',[None,'','  ',False])
async def test_registration_without_usable_join_link_is_controlled(monkeypatch,canary,join_url):
    module=load('utils.zoom.zoom');freeze(monkeypatch,module)
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json=scheduled(join_url=join_url)))) as client:
        with pytest.raises(HTTPException) as error:await module.load_zoom_registration(client,canary,HOST,NUMBER)
    assert (error.value.status_code,error.value.detail)==(502,'Unable to retrieve Zoom meeting.')


@pytest.mark.zoom(10)
@pytest.mark.parametrize('payload',[{}, {'meetings':{}}, {'meetings':[None]}, {'meetings':[{'uuid':'actual','start_time':'invalid'}]}])
async def test_unusable_instance_list_is_controlled(canary,payload):
    call=function(load('utils.zoom.zoom'),'load_zoom_past_sessions')
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json=payload))) as client:
        with pytest.raises(HTTPException) as error:await call(client,canary,HOST,NUMBER)
    assert (error.value.status_code,error.value.detail)==(502,'Error in listing Zoom sessions.')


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


@pytest.mark.zoom(9)
@pytest.mark.parametrize('operation',['load_zoom_meeting_candidates','load_zoom_registration'])
@pytest.mark.parametrize('settings',[{'use_pmi':True},{'use_pmi':False},{}])
async def test_settings_pmi_policy(monkeypatch,canary,operation,settings):
    module=load('utils.zoom.zoom');freeze(monkeypatch,module)
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json=scheduled(settings=settings)))) as client:
        if settings.get('use_pmi'):
            with pytest.raises(HTTPException) as error:
                await getattr(module,operation)(client,canary,HOST,NUMBER)
            assert error.value.status_code==422
        else:
            assert await getattr(module,operation)(client,canary,HOST,NUMBER)


@pytest.mark.zoom(9)
@pytest.mark.parametrize('now,cutoff', [
    (datetime(2026, 11, 6, 12, 34, 56, tzinfo=UTC), datetime(2026, 10, 1, tzinfo=UTC)),
    (datetime(2026, 1, 31, 12, tzinfo=UTC), datetime(2025, 12, 1, tzinfo=UTC)),
    (datetime(2028, 3, 31, 12, tzinfo=UTC), datetime(2028, 2, 1, tzinfo=UTC)),
])
@pytest.mark.parametrize('boundary', ['before', 'exact', 'recent', 'now', 'future'])
@pytest.mark.parametrize('recurring', [False, True])
async def test_registration_and_candidates_share_inclusive_previous_month_cutoff(
        monkeypatch, canary, now, cutoff, boundary, recurring):
    module = load('utils.zoom.zoom')
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return now
    monkeypatch.setattr(module, 'datetime', Clock)
    start = {'before': cutoff-timedelta(microseconds=1), 'exact': cutoff,
             'recent': now-timedelta(days=1), 'now': now, 'future': now+timedelta(days=1)}[boundary]
    occurrence = 'selected' if recurring else None
    payload = scheduled(type=8 if recurring else 2, start_time=start.isoformat())
    if recurring:
        payload['occurrences'] = [dict(occurrence_id=occurrence, start_time=start.isoformat(), status='available')]
    async with httpx.AsyncClient(transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json=payload))) as client:
        candidates = await module.load_zoom_meeting_candidates(client, canary, HOST, NUMBER)
        if boundary == 'before':
            assert candidates == []
            with pytest.raises(HTTPException) as error:
                await module.load_zoom_registration(client, canary, HOST, NUMBER, occurrence)
            assert error.value.status_code == 422
        else:
            assert candidates == [dict(title='Zoom title', start_time=start, zoom_number=NUMBER, occurrence_id=occurrence)]
            registered = await module.load_zoom_registration(client, canary, HOST, NUMBER, occurrence)
            assert registered['scheduled_time'] == start and registered['occurrence_id'] == occurrence
