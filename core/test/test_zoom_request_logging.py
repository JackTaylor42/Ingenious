import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from fastapi import HTTPException

from support import bind
from zoom_support import database, function, load, request

pytestmark = pytest.mark.zoom(3)


async def test_request_parser_logs_metadata_without_code_or_sql_insert(monkeypatch,canary,caplog):
    module=load('utils.verify.verify');parse=function(module,'parse_api_request')
    db=database();check=AsyncMock(return_value=True);bind(monkeypatch,module,'validate_session',check)
    incoming=request(dict(user_id=7,args={'code':canary,'extra':canary}),
                     app=SimpleNamespace(state=SimpleNamespace(pool=db)))
    incoming.scope['headers']=[(b'authorization',('Bearer '+canary).encode())]
    with caplog.at_level(logging.INFO):parsed=await parse(incoming,'zoom/connect')
    assert parsed==dict(user_id=7,args={'code':canary,'extra':canary})
    UUID(incoming.state.request_id)
    check.assert_awaited_once_with(db,7,canary,logout=False)
    assert db.calls==[] and canary not in caplog.text
    records=[record for record in caplog.records if getattr(record,'operation',None)=='zoom/connect']
    assert len(records)==1
    assert records[0].user_id==7 and records[0].request_id==incoming.state.request_id
    assert hasattr(records[0],'request_ts')


async def test_request_identity_exists_before_body_parsing():
    module=load('utils.verify.verify');parse=function(module,'parse_api_request')
    incoming=request()
    import json
    async def malformed():
        UUID(incoming.state.request_id)
        raise json.JSONDecodeError('synthetic','',0)
    incoming.json=malformed
    with pytest.raises(HTTPException) as error:await parse(incoming,'zoom/connect')
    assert error.value.status_code==400


async def test_request_ids_are_unique_and_args_no_longer_need_jsonb(monkeypatch,canary):
    module=load('utils.verify.verify');parse=function(module,'parse_api_request')
    db=database();bind(monkeypatch,module,'validate_session',AsyncMock(return_value=True))
    requests=[request(dict(user_id=7,args={'unused':'\u0000','code':canary}),
                      app=SimpleNamespace(state=SimpleNamespace(pool=db))) for _ in range(2)]
    for incoming in requests:
        incoming.scope['headers']=[(b'authorization',('Bearer '+canary).encode())]
        assert (await parse(incoming,'zoom/connect'))['args']['unused']=='\u0000'
        UUID(incoming.state.request_id)
    assert requests[0].state.request_id!=requests[1].state.request_id and db.calls==[]
