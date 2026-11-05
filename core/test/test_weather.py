import asyncio
from unittest.mock import Mock

import pytest

from support import bind, assert_controlled


async def weather(module,lat,lon):
    tool=module.get_weather
    return await (tool.coroutine if hasattr(tool,'coroutine') else tool)(lat,lon)


@pytest.mark.parametrize('lat,lon',[(-90,-180),(90,180),(0,0),(42.28,-83.74)])
async def test_weather_success_uses_local_client(modules,monkeypatch,lat,lon):
    import httpx
    calls=[]
    clients=[]
    def respond(request):
        calls.append(request)
        assert request.url.host=='api.open-meteo.com'
        assert request.url.params['current']=='temperature_2m'
        assert request.url.params['temperature_unit']=='celsius'
        assert float(request.url.params['latitude'])==lat
        assert float(request.url.params['longitude'])==lon
        return httpx.Response(200,json={'current':{'temperature_2m':17.5}})
    real=httpx.AsyncClient
    def client(*args,**kwargs):
        assert kwargs.get('timeout','missing') is None
        c=real(transport=httpx.MockTransport(respond),**kwargs);clients.append(c);return c
    monkeypatch.setattr(httpx,'AsyncClient',client)
    result=await weather(modules('toolbox'),lat,lon)
    assert '17.5' in str(result) and len(calls)==1
    assert all(c.is_closed for c in clients)


@pytest.mark.parametrize('lat,lon',[(91,0),(-91,0),(0,181),(0,-181),(float('nan'),0),(0,float('inf')),(-float('inf'),0)])
async def test_weather_invalid_coordinates_never_open_client(modules,monkeypatch,lat,lon):
    import httpx
    monkeypatch.setattr(httpx,'AsyncClient',Mock(side_effect=AssertionError('Invalid coordinates must fail first')))
    with pytest.raises(ValueError):await weather(modules('toolbox'),lat,lon)


@pytest.mark.parametrize('failure',[400,401,429,500,'json','current','temperature','null','transport','cancel'])
async def test_weather_errors_propagate_once_and_close(modules,monkeypatch,canary,caplog,failure):
    import httpx
    calls=[];clients=[]
    def respond(request):
        calls.append(request)
        if failure=='transport':raise httpx.ConnectError(canary,request=request)
        if failure=='cancel':raise asyncio.CancelledError()
        if isinstance(failure,int):return httpx.Response(failure,text=canary)
        if failure=='json':return httpx.Response(200,text='invalid json')
        return httpx.Response(200,json={'current':{},'temperature':{'current':{}},'null':{'current':{'temperature_2m':None}}}.get(failure,{}))
    real=httpx.AsyncClient
    def client(*args,**kwargs):
        c=real(transport=httpx.MockTransport(respond),**kwargs);clients.append(c);return c
    monkeypatch.setattr(httpx,'AsyncClient',client)
    with caplog.at_level('DEBUG'):
        with pytest.raises(asyncio.CancelledError if failure=='cancel' else Exception):
            await weather(modules('toolbox'),0,0)
    assert len(calls)==1 and all(c.is_closed for c in clients)
    assert_controlled(caplog.text,canary)
    if isinstance(failure,int):
        assert str(failure) in caplog.text
        assert all(r.exc_info is None for r in caplog.records if r.name.startswith(('utils.harness','handlers')))
