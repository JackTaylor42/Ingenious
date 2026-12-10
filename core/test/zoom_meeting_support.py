"""Boundary spies for the planned meeting handlers; native tests prove SQL meaning."""
import secrets
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock

from information_support import patch_dependency
from zoom_support import NOW, database, function, load, request

NUMBER=98765432101
CONFLICT='Zoom session is already assigned to another meeting in this organization.'
APIS={
    'check':('handle_check_zoom_meeting',{'zoom_number':NUMBER}),
    'add':('handle_add_zoom_meeting',{'org_id':11,'meeting_visibility':None,'title':' User Defined Title ',
                                   'zoom_number':NUMBER}),
    'sessions':('handle_zoom_meeting_sessions',{'meeting_id':31}),
    'transcript':('handle_zoom_meeting_transcript',{'meeting_id':31,'uuid':'actual'}),
}


class Endpoint:
    def __init__(self,monkeypatch,operation,tmp_path):
        self.module=load('handlers.zoom')
        self.handler=function(self.module,APIS[operation][0])
        self.operation='zoom/meeting/'+operation
        self.args=deepcopy(APIS[operation][1]);self.db=database();self.events=self.db.events
        self.row=dict(meeting_id=31,org_id=11,user_id=99,meeting_zoom_number=NUMBER,meeting_zoom_uuid=None,
                      actual_time=None,scheduled_time=NOW,meeting_title='User Defined Title',
                      transcript_status='pending',summary_status='pending',meeting_visibility=None)
        self.verified=dict(uuid='actual',id=NUMBER,host_id='connected-host',start_time=NOW,end_time=NOW)
        self.access=secrets.token_urlsafe(24)
        self.client=object();self.path=tmp_path/'transcripts';self.path.mkdir()
        monkeypatch.setenv('TRANSCRIPT_DIRECTORY',str(self.path))
        self.app=SimpleNamespace(state=SimpleNamespace(pool=self.db,search={},zoom_client=self.client,chat_guards={7:'chat-owner'},meeting_guards={}))
        async def parse(incoming):
            incoming.state.request_id='meeting-request'
            return await incoming.json()
        async def associate(*args,**kwargs):
            self.events.append('associate')
            return 1
        async def summary(*args,**kwargs):
            assert 'associate' in self.events and 'commit' in self.events[self.events.index('associate')+1:]
            self.events.append('summary')
            return {'meeting_uuid':'actual','summary_content':'# Original\nZoom summary text\n'}
        async def status(connection,meeting_id,status):
            assert meeting_id==31
            self.events.append('status:'+status)
            return 1
        self.dependencies={
            'validate_api_request':AsyncMock(side_effect=parse),
            'delete_meeting_chunks':AsyncMock(return_value=0),
            'publish_keyword_changes':AsyncMock(return_value=None),
            'embed_index_meeting_summary':AsyncMock(return_value=None),
            'check_zoom_access':AsyncMock(return_value={'access_token':self.access,'issuer_user_id':'connected-host'}),
            'list_organization_members':AsyncMock(return_value=[{'user_id':7,'role_id':1,'can_edit_meeting':True}]),
            'list_organization_roles':AsyncMock(return_value=[{'role_id':1},{'role_id':2},{'role_id':4}]),
            'lock_organization':AsyncMock(return_value=None),
            'load_meeting_row':AsyncMock(side_effect=lambda *args:deepcopy(self.row)),
            'load_meeting_detail':AsyncMock(side_effect=lambda *args:deepcopy(self.row)),
            'load_zoom_meeting_candidates':AsyncMock(return_value=[{'title':'Zoom title','start_time':NOW,
                'zoom_number':NUMBER,'occurrence_id':None}]),
            'load_zoom_registration':AsyncMock(return_value={'zoom_number':NUMBER,
                'occurrence_id':None,'scheduled_time':NOW,'join_url':'https://example.invalid/fresh'}),
            'insert_zoom_meeting':AsyncMock(return_value=31),
            'load_zoom_past_session':AsyncMock(side_effect=lambda *args:deepcopy(self.verified)),
            'load_zoom_past_sessions':AsyncMock(return_value=[{'uuid':'actual','start_time':NOW,'end_time':NOW}]),
            'associate_zoom_meeting_session':AsyncMock(side_effect=associate),
            'load_zoom_meeting_summary':AsyncMock(side_effect=summary),
            'set_zoom_transcript_status':AsyncMock(side_effect=status),
        }
        for name,value in self.dependencies.items():
            patch_dependency(monkeypatch,self.module,name,value,required=False)

    async def invoke(self,args=None,user_id=7):
        incoming=request({'user_id':user_id,'args':self.args if args is None else args},app=self.app)
        return await self.handler(incoming)

    def called(self,name):
        return self.dependencies[name].await_args_list
