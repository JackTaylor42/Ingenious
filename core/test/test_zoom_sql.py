from copy import deepcopy

import pytest

from zoom_support import credential, database, function, load, tokens

pytestmark = pytest.mark.zoom(2)


@pytest.mark.parametrize('name',[
    'load_credential','lock_issuer_credentials','upsert_credential','update_issuer_credentials','delete_issuer_credentials'])
async def test_credential_sql_keeps_connection_and_transaction_caller_owned(name):
    module=load('utils.db.credentials');call=function(module,name)
    db=database();db.row=credential();db.rows=[db.row];issued=tokens()
    args={'load_credential':(7,'zoom'),'lock_issuer_credentials':('zoom','shared'),
          'upsert_credential':(7,'zoom','shared',issued),
          'update_issuer_credentials':('zoom','shared',issued),
          'delete_issuer_credentials':('zoom','shared')}[name]
    before=deepcopy(args);result=await call(db,*args)
    if name=='load_credential':assert result==db.row
    elif name=='lock_issuer_credentials':assert result==db.rows
    elif name=='upsert_credential':assert result is None
    else:assert result==1
    assert args==before and db.calls
    assert not {'lease_enter','transaction_enter','commit','rollback','lease_exit'} & set(db.events)


async def test_group_lock_binds_identity_orders_rows_and_uses_no_key_update():
    call=function(load('utils.db.credentials'),'lock_issuer_credentials')
    db=database();db.rows=[]
    assert await call(db,'zoom','shared')==[]
    assert len(db.calls)==1
    sql,params=db.calls[0];sql=' '.join(sql.lower().split())
    assert 'for no key update' in sql and 'order by user_id' in sql
    assert params==('zoom','shared')


@pytest.mark.parametrize('name',['load_credential','lock_issuer_credentials'])
async def test_missing_credential_result(name):
    call=function(load('utils.db.credentials'),name);db=database();db.row=None;db.rows=[]
    args=(7,'zoom') if name=='load_credential' else ('zoom','shared')
    assert await call(db,*args)==(None if name=='load_credential' else [])


@pytest.mark.parametrize('name',['lock_issuer_credentials','update_issuer_credentials','delete_issuer_credentials'])
async def test_sql_failure_is_not_translated_or_committed(name):
    call=function(load('utils.db.credentials'),name);db=database();db.fail='execute'
    args=('zoom','shared',tokens()) if name=='update_issuer_credentials' else ('zoom','shared')
    with pytest.raises(RuntimeError):await call(db,*args)
    assert 'commit' not in db.events
