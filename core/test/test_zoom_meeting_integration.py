"""Real parser/handlers/SQL/files with native PostgreSQL and mocked Zoom HTTP."""
from datetime import timedelta

import httpx
import pytest

from support import asgi_call
from session_support import session_headers
from information_support import response
from test_postgres import postgres, create_organization, second_user
from test_information_postgres import add_meeting
from zoom_meeting_support import APIS, CONFLICT, NUMBER
from zoom_support import NOW, freeze, function, load, tokens

pytestmark=[pytest.mark.database,pytest.mark.integration]


def require_handlers():
    for name,_ in APIS.values():function(load('handlers.zoom'),name)


@pytest.fixture
async def workflow(postgres,monkeypatch,tmp_path):
    p=postgres;org=await create_organization(p);other_org=await create_organization(p)
    protocol=load('utils.zoom.zoom');freeze(monkeypatch,protocol)
    freeze(monkeypatch,load('utils.zoom.credential'))
    issued=tokens()
    async with p.pool.connection() as c:
        await load('utils.db.credentials').upsert_credential(c,p.user,'zoom','connected-host',issued)
    content='# Original\nMeeting summary 世界\n';failures={};calls=[]
    def respond(request):
        calls.append(request)
        assert request.headers['authorization']=='Bearer '+issued['access_token']
        if request.url.path in failures:
            return httpx.Response(failures[request.url.path],json={'code':99999,'message':'synthetic provider failure'})
        if request.url.path=='/v2/users/me/meetings':
            return httpx.Response(200,json={'meetings':[dict(id=NUMBER,type=2,topic='Zoom title',start_time=(NOW+timedelta(days=3)).isoformat())]})
        if request.url.path==f'/v2/meetings/{NUMBER}':
            return httpx.Response(200,json=dict(id=NUMBER,type=2,host_id='connected-host',topic='Zoom title',
                start_time=(NOW+timedelta(days=3)).isoformat(),join_url='https://example.invalid/fresh'))
        if request.url.path.endswith('/instances'):
            return httpx.Response(200,json={'meetings':[{'uuid':'actual','start_time':(NOW-timedelta(hours=2)).isoformat()}]})
        if request.url.path.startswith('/v2/past_meetings/'):
            actual=request.url.path.rsplit('/',1)[-1]
            return httpx.Response(200,json=dict(uuid=actual,id=NUMBER,host_id='connected-host',
                start_time=(NOW-timedelta(hours=2)).isoformat(),end_time=(NOW-timedelta(hours=1)).isoformat()))
        if request.url.path.endswith('/meeting_summary'):
            actual=request.url.path.split('/')[-2]
            return httpx.Response(200,json={'meeting_uuid':actual,'summary_content':content})
        pytest.fail('Unexpected provider operation')
    main=load('main');app=main.app
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        for name,value in [('pool',p.pool),('search',{}),('zoom_client',client),('chat_guards',{}),('meeting_guards',{})]:
            monkeypatch.setattr(app.state,name,value,raising=False)
        monkeypatch.setenv('TRANSCRIPT_DIRECTORY',str(tmp_path))
        async def call(operation,args,user=None):
            user_id=p.user if user is None else user
            headers=await session_headers(p.pool,user_id)
            return response(await asgi_call(app,{'user_id':user_id,'args':args},
                                            path='/zoom/meeting/'+operation,headers=headers))
        yield dict(p=p,org=org,other_org=other_org,app=app,path=tmp_path,call=call,content=content,failures=failures,calls=calls,issued=issued)


@pytest.mark.zoom(12)
async def test_native_complete_registration_listing_retrieval_and_retry(workflow):
    require_handlers()
    w=workflow;call=w['call'];p=w['p']
    status,body=await call('check',{'zoom_number':NUMBER})
    assert status==200 and body['meetings'][0]['title']=='Zoom title'
    status,body=await call('add',dict(org_id=w['org'],meeting_visibility='all',title=' My Title ',
                                      zoom_number=NUMBER))
    assert status==201;meeting=body['meeting_id']
    async with p.pool.connection() as c:
        row=await (await c.execute('SELECT * FROM meetings WHERE meeting_id=%s',(meeting,))).fetchone()
        assert row['meeting_zoom_uuid'] is None and row['actual_time'] is None and row['meeting_title']=='My Title'
    status,body=await call('sessions',{'meeting_id':meeting})
    assert status==200 and body['sessions'][0]['uuid']=='actual'
    assert await call('transcript',{'meeting_id':meeting,'uuid':'actual'})==(204,None)
    assert (w['path']/f'{meeting}.md').read_text()==w['content']
    async with p.pool.connection() as c:
        row=await (await c.execute('SELECT * FROM meetings WHERE meeting_id=%s',(meeting,))).fetchone()
        assert row['meeting_zoom_uuid']=='actual' and row['actual_time']==NOW-timedelta(hours=2)
        assert row['transcript_status']=='ready' and row['summary_status']=='pending'
        assert row['meeting_title']=='My Title' and row['scheduled_time']==NOW+timedelta(days=3)
    assert await call('transcript',{'meeting_id':meeting,'uuid':'actual'})==(204,None)
    assert w['app'].state.meeting_guards=={} and w['app'].state.chat_guards=={}


@pytest.mark.zoom(12)
async def test_native_same_org_duplicate_rejected_but_other_org_and_self_retry_allowed(workflow):
    require_handlers()
    w=workflow;p=w['p'];call=w['call']
    first=await add_meeting(p,w['org'],meeting_zoom_number=NUMBER)
    second=await add_meeting(p,w['org'],meeting_zoom_number=NUMBER+1)
    cross=await add_meeting(p,w['other_org'],meeting_zoom_number=NUMBER)
    assert await call('transcript',{'meeting_id':first,'uuid':'actual'})==(204,None)
    async with p.pool.connection() as c:
        await c.execute('UPDATE meetings SET meeting_zoom_number=%s WHERE meeting_id=%s',(NUMBER,second))
    before=len(w['calls'])
    assert await call('transcript',{'meeting_id':second,'uuid':'actual'})==(409,{'detail':CONFLICT})
    assert not any(request.url.path.endswith('/meeting_summary') for request in w['calls'][before:])
    assert not (w['path']/f'{second}.md').exists()
    async with p.pool.connection() as c:
        row=await (await c.execute('SELECT meeting_zoom_uuid,actual_time,transcript_status FROM meetings WHERE meeting_id=%s',(second,))).fetchone()
        assert row==dict(meeting_zoom_uuid=None,actual_time=None,transcript_status='pending')
    assert await call('transcript',{'meeting_id':cross,'uuid':'actual'})==(204,None)
    assert await call('transcript',{'meeting_id':first,'uuid':'actual'})==(204,None)
    assert (w['path']/f'{cross}.md').read_text()==w['content']


@pytest.mark.zoom(12)
async def test_native_missing_summary_records_happened_error_then_manual_retry(workflow):
    require_handlers()
    w=workflow;p=w['p'];meeting=await add_meeting(p,w['org'],meeting_zoom_number=NUMBER)
    w['failures']['/v2/meetings/actual/meeting_summary']=404
    assert await w['call']('transcript',{'meeting_id':meeting,'uuid':'actual'})==(422,{'detail':'Zoom summary is unavailable.'})
    async with p.pool.connection() as c:
        row=await (await c.execute('SELECT meeting_zoom_uuid,actual_time,transcript_status FROM meetings WHERE meeting_id=%s',(meeting,))).fetchone()
        assert row['meeting_zoom_uuid']=='actual' and row['actual_time'] is not None and row['transcript_status']=='error'
    w['failures'].clear()
    assert await w['call']('transcript',{'meeting_id':meeting,'uuid':'actual'})==(204,None)
    assert (w['path']/f'{meeting}.md').exists()


@pytest.mark.zoom(12)
async def test_native_processed_summary_preserves_association_and_file(workflow):
    require_handlers()
    w=workflow;p=w['p'];meeting=await add_meeting(p,w['org'],meeting_zoom_number=NUMBER)
    assert await w['call']('transcript',{'meeting_id':meeting,'uuid':'actual'})==(204,None)
    async with p.pool.connection() as c:
        await c.execute("UPDATE meetings SET summary_status='ready' WHERE meeting_id=%s",(meeting,))
    before=list(w['calls']);original=(w['path']/f'{meeting}.md').read_bytes()
    assert await w['call']('transcript',{'meeting_id':meeting,'uuid':'other'})==(409,{'detail':'Meeting has already been processed.'})
    assert len(w['calls'])==len(before)+1
    assert w['calls'][-1].url.path=='/v2/past_meetings/other'
    assert (w['path']/f'{meeting}.md').read_bytes()==original
    async with p.pool.connection() as c:
        row=await (await c.execute('SELECT meeting_zoom_uuid,transcript_status FROM meetings WHERE meeting_id=%s',(meeting,))).fetchone()
        assert row==dict(meeting_zoom_uuid='actual',transcript_status='ready')


@pytest.mark.zoom(12)
async def test_native_resource_401_does_not_refresh_delete_credentials_or_mutate(workflow):
    require_handlers()
    w=workflow;p=w['p'];meeting=await add_meeting(p,w['org'],meeting_zoom_number=NUMBER)
    w['failures']['/v2/past_meetings/actual']=401
    assert await w['call']('transcript',{'meeting_id':meeting,'uuid':'actual'})==(403,{'detail':'Zoom authorization required.'})
    assert all(request.method=='GET' for request in w['calls'])
    async with p.pool.connection() as c:
        assert await load('utils.db.credentials').load_credential(c,p.user,'zoom') is not None
        row=await (await c.execute('SELECT meeting_zoom_uuid,actual_time,transcript_status FROM meetings WHERE meeting_id=%s',(meeting,))).fetchone()
        assert row==dict(meeting_zoom_uuid=None,actual_time=None,transcript_status='pending')
    assert w['app'].state.meeting_guards=={}


@pytest.mark.zoom(12)
@pytest.mark.parametrize('position',[None,'Member','Executive'])
async def test_native_manual_authority_comes_from_meetings_org_not_frontend(workflow,position):
    require_handlers()
    w=workflow;p=w['p'];meeting=await add_meeting(p,w['org'],meeting_zoom_number=NUMBER)
    user=await second_user(p)
    if position:
        async with p.pool.connection() as c:
            await c.execute('INSERT INTO belongs(user_id,org_id,position) VALUES (%s,%s,%s)',(user,w['org'],position))
    async with p.pool.connection() as c:
        await load('utils.db.credentials').upsert_credential(c,user,'zoom','connected-host',w['issued'])
    status,_=await w['call']('sessions',{'meeting_id':meeting},user=user)
    assert status==(200 if position=='Executive' else 422)


@pytest.mark.zoom(12)
@pytest.mark.parametrize('route',['/webhook/zoom/end_meeting','/webhook/zoom/meeting_summary','/zoom/access'])
async def test_excluded_zoom_routes_are_not_registered(workflow,route):
    assert route not in {getattr(item,'path',None) for item in workflow['app'].routes}
