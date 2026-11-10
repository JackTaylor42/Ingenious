from copy import deepcopy

import pytest
from psycopg.errors import UniqueViolation

from information_support import Endpoint, api, person

pytestmark=pytest.mark.information(8)


async def test_read_organization_role_name_and_username_tie_order(monkeypatch):
    endpoint=Endpoint(monkeypatch,api('organizations/read'))
    roster=[person(i)|{'position':role,'first_name':first,'last_name':last,'user_name':username} for i,role,first,last,username in
      [(8,'Executive','b','a','exec-b'),(9,'Member','a','a','member'),(7,'Leader','z','z','leader'),
       (10,'Executive','a','b','exec-a'),(12,'Member','a','a','aa'),(13,'Member','a','b','ab')]]
    endpoint.overrides['list_organization_members']=lambda connection,org_id,user_ids=None:[row for row in roster if user_ids is None or row['user_id'] in user_ids];before=deepcopy(roster)
    status,body=await endpoint.invoke()
    assert status==200 and set(body)=={'org_name','people_count','people'}
    assert body['org_name']=='club' and body['people_count']==6
    assert [p['user_id'] for p in body['people']]==[7,10,8,12,9,13]
    assert [p['position'] for p in body['people']]==['Leader','Executive','Executive','Member','Member','Member']
    assert roster==before
    assert all(set(p)=={'user_id','user_name','first_name','last_name','position'} for p in body['people'])


@pytest.mark.parametrize('empty',[False,True])
async def test_list_organizations_role_then_name(monkeypatch,empty):
    endpoint=Endpoint(monkeypatch,api('organizations/list'))
    endpoint.overrides['list_user_organizations']=[] if empty else [
      dict(org_id=i,org_name=name,position='Leader' if leader==7 else role) for i,name,leader,role in
      [(1,'z',7,'Executive'),(2,'a',8,'Member'),(3,'b',8,'Executive'),(4,'a',7,'Executive'),(5,'a',8,'Executive')]]
    status,body=await endpoint.invoke()
    assert status==200 and set(body)=={'organizations'}
    assert [row['org_id'] for row in body['organizations']]==([] if empty else [4,1,5,3,2])
    assert all(set(row)=={'org_id','org_name','position'} for row in body['organizations'])


@pytest.mark.parametrize('query',[' Club ','CLUB',''])
@pytest.mark.parametrize('found',[False,True])
async def test_search_exact_or_complete_fallback(query,found,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('organizations/search'))
    match={'org_id':11,'org_name':'club'}
    endpoint.overrides['find_organization']=match if found else None
    endpoint.overrides['list_all_organizations']=[{'org_id':1,'org_name':'a'},match]
    status,body=await endpoint.invoke({'query':query})
    assert status==200 and body=={'found':found,'organizations':[match] if found else endpoint.overrides['list_all_organizations']}
    assert endpoint.named('find_organization')[0][1]==query.strip().lower()
    assert bool(endpoint.named('list_all_organizations')) is not found


async def test_register_normalization_and_atomic_leader_membership(monkeypatch):
    endpoint=Endpoint(monkeypatch,api('organizations/register'))
    assert await endpoint.invoke({'org_name':'  New CLUB  '})==(201,{'org_id':11,'org_name':'new club'})
    assert endpoint.named('insert_organization')[0][1:3]==('new club',7)
    assert endpoint.named('insert_membership')==[(endpoint.db,11,7,'Executive')]
    assert endpoint.names().index('insert_organization')<endpoint.names().index('insert_membership')


@pytest.mark.parametrize('name',['','   ','\t\n'])
async def test_register_blank_name(name,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('organizations/register'))
    status,body=await endpoint.invoke({'org_name':name})
    assert status==422 and set(body)=={'detail'} and endpoint.names()==['parse_api_request']


async def test_register_duplicate_name_is_409(monkeypatch):
    endpoint=Endpoint(monkeypatch,api('organizations/register'));endpoint.errors['insert_organization']=UniqueViolation('synthetic duplicate')
    status,body=await endpoint.invoke()
    assert status==409 and set(body)=={'detail'} and not endpoint.named('insert_membership')
    assert 'rollback' in endpoint.db.events


@pytest.mark.parametrize('failure',['insert_membership','delete_organization'])
async def test_organization_action_failure_rolls_back(monkeypatch,failure):
    endpoint=Endpoint(monkeypatch,api('organizations/register' if failure=='insert_membership' else 'organizations/delete'))
    endpoint.errors[failure]=RuntimeError('synthetic failure')
    with pytest.raises(RuntimeError):await endpoint.invoke()
    assert endpoint.db.released and 'rollback' in endpoint.db.events
