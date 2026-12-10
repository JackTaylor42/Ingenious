"""Information contract data and boundary doubles; no replacement business logic."""
import importlib
import json
from copy import deepcopy
from datetime import UTC, date, datetime
from types import FunctionType, ModuleType
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI

from support import Database, asgi_call

NOW=datetime(2026,11,4,12,tzinfo=UTC)
FIELDS=('task_name','status','task_visibility','overview','due_date','to_dos','assignees')
PERSON_KEYS={'user_id','user_name','first_name','last_name'}
TASK_KEYS={'task_id','task_name','task_visibility','status','due_date','assignees'}
MEETING_KEYS={'meeting_id','meeting_title','meeting_time','meeting_visibility','has_happened',
              'transcript_status','summary_status','registered_by'}
SUMMARY_KEYS=('topics','decisions','people_mentioned','proposed_tasks')

# Step, module, function, route, success status, smallest valid argument object.
APIS=[
 (8,'organizations','handle_read_organization','organizations/read',200,{'org_id':11}),
 (8,'organizations','handle_list_organizations','organizations/list',200,{}),
 (8,'organizations','handle_search_organizations','organizations/search',200,{'query':'club'}),
 (8,'organizations','handle_register_organization','organizations/register',201,{'org_name':'club'}),
 (8,'organizations','handle_delete_organization','organizations/delete',204,{'org_id':11}),
 (9,'members','handle_add_member','organizations/add-member',204,{'org_id':11}),
 (9,'members','handle_preview_member_role','organizations/member-role-preview',200,{'org_id':11,'member_user_id':8,'role_id':2}),
 (9,'members','handle_change_member_role','organizations/member-role',204,{'org_id':11,'member_user_id':8,'role_id':2}),
 (9,'members','handle_transfer_leadership','organizations/transfer-leadership',204,{'org_id':11,'new_leader_user_id':8}),
 (9,'members','handle_remove_member','organizations/remove-member',204,{'org_id':11,'member_user_id':8}),
 (9,'members','handle_leave_organization','organizations/leave',204,{'org_id':11}),
 (9,'users','handle_delete_user','users/delete',204,{}),
 (10,'tasks','handle_list_tasks','tasks/list',200,{'org_id':11,'scope':'all'}),
 (10,'tasks','handle_create_task','tasks/create',201,{'org_id':11,'task_name':'Task','task_visibility':None}),
 (10,'tasks','handle_read_task','tasks/read',200,{'task_id':21}),
 (10,'tasks','handle_read_task_history','tasks/history',200,{'task_id':21}),
 (10,'tasks','handle_change_task_overview','tasks/overview',204,{'org_id':11,'task_id':21,'overview':'new'}),
 (10,'tasks','handle_change_task_to_dos','tasks/to-dos',204,{'org_id':11,'task_id':21,'to_dos':['new']}),
 (10,'tasks','handle_change_task_due_date','tasks/due-date',204,{'org_id':11,'task_id':21,'due_date':'2026-12-01'}),
 (10,'tasks','handle_change_task_status','tasks/status',204,{'org_id':11,'task_id':21,'status':'complete'}),
 (10,'tasks','handle_change_task_visibility','tasks/visibility',204,{'org_id':11,'task_id':21,'task_visibility':[1]}),
 (10,'tasks','handle_change_task_assignees','tasks/assignees',204,{'org_id':11,'task_id':21,'add':[9],'remove':[8]}),
 (10,'tasks','handle_delete_task','tasks/delete',204,{'org_id':11,'task_id':21}),
 (11,'meetings','handle_list_meetings','meetings/list',200,{'org_id':11}),
 (11,'meetings','handle_read_meeting','meetings/read',200,{'meeting_id':31}),
 (11,'meetings','handle_preview_meeting_visibility','meetings/visibility-preview',200,{'meeting_id':31,'meeting_visibility':[1]}),
 (11,'meetings','handle_change_meeting_visibility','meetings/visibility',204,{'org_id':11,'meeting_id':31,'meeting_visibility':[1]}),
 (11,'meetings','handle_delete_meeting','meetings/delete',204,{'org_id':11,'meeting_id':31}),
]
SQL={
 'users':(1,{'check_user':(7,), 'load_users':([7,8],), 'delete_user':(7,)}),
 'organizations':(2,{'get_organization':(11,), 'lock_organization':(11,), 'list_user_organizations':(7,),
  'find_organization':('club',), 'list_all_organizations':(), 'list_user_led_organizations':(7,),
  'insert_organization':('club',7,NOW), 'update_organization_leader':(11,8), 'delete_organization':(11,)}),
 'members':(2,{'list_organization_members':(11,[7,8]), 'insert_member':(11,8),
  'update_member_role':(11,8,'Executive'), 'delete_member':(11,8)}),
 'tasks':(3,{'load_organization_tasks':(11,), 'load_task_row':(21,), 'load_task_detail':(21,), 'load_one_task_full_history':(21,), 'count_task_history':(21,),
  'load_meeting_related_tasks':(31,), 'insert_task':(11,False,7,None), 'insert_manual_snapshot':(21,7,None), 'delete_task':(21,)}),
 'meetings':(3,{'load_organization_meetings':(11,), 'load_meeting_row':(31,), 'load_meeting_detail':(31,), 'set_meeting_visibility':(31,'executives'), 'delete_meeting':(31,)})}


def load(name):
    try:return importlib.import_module(name)
    except ModuleNotFoundError as error:
        pytest.fail(f'Missing implementation/dependency: {error.name}; see core/test/information.md',pytrace=False)


def person(user_id):
    return dict(user_id=user_id,user_name=f'user{user_id}',first_name='first',last_name=f'last{user_id}')


def snapshot(**changes):
    return dict(task_id=21,org_id=11,task_history_id=101,task_name='Task',status='incomplete',
                task_visibility=None,source_meeting_id=None,meeting_visibility=None,overview='old',due_date=date(2026,11,20),to_dos=['one','two'],
                assignees=[7,8],meeting_id=None,editor=7,task_history_ts=NOW) | changes


def changing(row):return deepcopy({key:row[key] for key in FIELDS})


def meeting(**changes):
    return dict(meeting_id=31,org_id=11,meeting_title='Meeting',meeting_zoom_uuid='occurrence',
                meeting_zoom_number=98765432101,meeting_zoom_link='https://example.invalid/meeting',
                scheduled_time=NOW,actual_time=None,meeting_time=NOW,has_happened=False,
                meeting_registered_time=NOW,meeting_visibility=None,transcript_status='pending',
                summary_status='pending',registered_by=person(7)) | changes


def patch_dependency(monkeypatch,module,name,value,*,required=True):
    found=False
    if hasattr(module,name):monkeypatch.setattr(module,name,value);found=True
    for imported in list(vars(module).values()):
        if isinstance(imported,ModuleType) and hasattr(imported,name):
            monkeypatch.setattr(imported,name,value);found=True
        if (isinstance(imported,FunctionType) and imported.__module__.startswith('utils.information.')
                and imported.__globals__ is not vars(module)
                and name in imported.__globals__):
            monkeypatch.setitem(imported.__globals__,name,value);found=True
    if required:assert found,f'Update binding for {module.__name__}.{name}; preserve behavioral assertions'


def response(frames):
    status=next(frame['status'] for frame in frames if frame['type']=='http.response.start')
    raw=b''.join(frame.get('body',b'') for frame in frames if frame['type']=='http.response.body')
    return status,json.loads(raw) if raw else None


class Endpoint:
    """Run one real handler with audited input and SQL/reasoning dependency spies."""
    def __init__(self,monkeypatch,api):
        self.api=api;self.module=load('handlers.'+api[1]);self.db=Database();self.calls=[]
        self.positions={7:'Leader',8:'Executive',9:'Member'};self.overrides={};self.errors={}
        self.app=FastAPI();self.app.state.pool=self.db;self.app.state.chat_guards={};self.app.state.search={};self.app.state.meeting_guards={}
        self.app.add_api_route('/'+api[3],getattr(self.module,api[2]),methods=['POST'],status_code=api[4])
        self.monkeypatch=monkeypatch
        for name in ('embed_index_task_history','publish_keyword_changes'):
            patch_dependency(monkeypatch,self.module,name,AsyncMock(return_value=None),required=False)
        async def parse(request):
            api_name=api[3]
            self.calls.append(('validate_api_request',(request,api_name),{}))
            assert api_name==api[3]
            request.state.request_id=41
            body=await request.json()
            return {'user_id':body['user_id'],'args':body['args']}
        patch_dependency(monkeypatch,self.module,'validate_api_request',parse)
        names=set().union(*(set(functions) for _,functions in SQL.values())) | {
          'validate_assignees','visibility_effects','change_task_field','lock_user_account','has_other_president',
          'list_organization_roles',
          'remove_user_assignments','remove_membership','load_meeting_summary','filter_not_applied'}
        for name in names:
            patch_dependency(monkeypatch,self.module,name,AsyncMock(side_effect=self.operation(name)),required=False)
        # DEPRECATED: Diagnostic filtering is the one synchronous dependency in a handler.
        # Keep this spy until the planned reader drops the dependency.
        def diagnostics(entries,ids):
            self.calls.append(('filter_not_applied',(entries,ids),{}))
            return self.overrides.get('filter_not_applied',entries)
        patch_dependency(monkeypatch,self.module,'filter_not_applied',diagnostics,required=False)

    def operation(self,name):
        async def call(*args,**kwargs):
            self.calls.append((name,args,kwargs))
            if name in self.errors:raise self.errors[name]
            if name in self.overrides:
                value=self.overrides[name]
                return value(*args,**kwargs) if callable(value) else deepcopy(value)
            defaults={'get_organization':dict(org_id=11,org_name='club',leader_id=7,register_ts=NOW),
              'find_organization':dict(org_id=11,org_name='club'),'load_task_row':dict(task_id=21,org_id=11),'load_task_detail':snapshot(),
              'load_meeting_row':meeting(),'load_meeting_detail':meeting(),
              'count_task_history':3,'insert_task':dict(task_id=21,task_history_id=101),'insert_manual_snapshot':102,'insert_organization':11,
              'insert_member':1,'update_member_role':1,'delete_user':1,'delete_task':1,'delete_meeting':1,
              'delete_organization':1,'delete_member':1,'update_organization_leader':1,'set_meeting_visibility':1,
              'lock_organization':None,'lock_user_account':True,'has_other_president':True,'check_user':True,'load_meeting_summary':dict.fromkeys(SUMMARY_KEYS)}
            if name=='list_organization_members':
                ids=kwargs.get('user_ids',args[2] if len(args)>2 else None)
                legacy_roles={'Leader':1,'Member':2,'Executive':4}
                return [person(uid) | dict(role_id=legacy_roles.get(role, role), role_name=str(role),
                        can_edit_meeting=role in ('Leader','Executive',1,4), can_edit_task=role in ('Leader','Executive',1,4))
                        for uid,role in sorted(self.positions.items()) if ids is None or uid in ids]
            if name=='list_organization_roles':return [dict(role_id=role_id) for role_id in (1,2,4)]
            if name=='load_users':return [person(uid) for uid in sorted(set(args[1]))]
            if name=='validate_assignees':return list(dict.fromkeys(args[2]))
            if name=='change_task_field':return args[0] | {args[1]:args[2]}
            return deepcopy(defaults.get(name,[]))
        return call

    async def invoke(self,args=None):
        body={'user_id':7,'args':deepcopy(self.api[5] if args is None else args)}
        return response(await asgi_call(self.app,body,path='/'+self.api[3]))

    def named(self,name):return [args for called,args,_ in self.calls if called==name]
    def names(self):return [name for name,_,_ in self.calls]


def api(route):return next(item for item in APIS if item[3]==route)
