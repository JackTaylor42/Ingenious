"""Dependency milestones: compose real reasoning functions, replace only SQL boundaries."""
import ast
from copy import deepcopy
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from information_support import APIS, SQL, changing, load, patch_dependency, snapshot


@pytest.mark.information(5)
@pytest.mark.integration
async def test_change_field_composes_real_require_task(monkeypatch):
    access=load('utils.information.tasks');tasks=load('utils.information.tasks');connection=object()
    row=snapshot(status='complete')
    read=AsyncMock(return_value=row);patch_dependency(monkeypatch,access,'load_task',read)
    result=await tasks.change_task_field(connection,11,21,'overview','replacement')
    assert result is row and result['overview']=='replacement'
    assert result['task_history_id']==row['task_history_id']
    assert read.await_count==1 and read.call_args.args[0] is connection


@pytest.mark.information(6)
@pytest.mark.integration
async def test_membership_removal_composes_real_assignment_cleanup(monkeypatch):
    members=load('utils.information.members');tasks=load('utils.information.tasks');connection=object();calls=[]
    rows=[snapshot(),snapshot(task_id=22,status='complete',task_visibility='executives')]
    async def read(*args,**kwargs):
        calls.append('read');assert kwargs.get('assignee_id')==8 and kwargs.get('task_visibility') is None
        return rows
    async def delete(*args):calls.append('delete');return 1
    patch_dependency(monkeypatch,tasks,'load_organization_tasks',read)
    patch_dependency(monkeypatch,load('utils.information.tasks'),'load_task',
                     AsyncMock(side_effect=lambda connection,org_id,task_id:deepcopy(next(row for row in rows if row['task_id']==task_id))))
    patch_dependency(monkeypatch,members,'delete_membership',delete)
    result=await members.remove_membership(connection,11,8)
    assert calls==['read','delete']
    assert result==[dict(task_id=row['task_id'],snapshot=row|{'assignees':[7]}) for row in rows]


@pytest.mark.information(7)
@pytest.mark.zoom(17)
@pytest.mark.integration
async def test_summary_reader_returns_stored_people_and_visibility_skips(tmp_path,monkeypatch):
    import json
    from information_support import person
    from summary_support import skipped
    module=load('utils.information.meetings');monkeypatch.setenv('SUMMARY_DIRECTORY',str(tmp_path))
    entries=[skipped(task_name='z'),skipped(task_name='a'),skipped(task_name='a')]
    (tmp_path/'31.json').write_text(json.dumps(dict(topics=[],decisions=['Agreed'],
      people_mentioned=[person(8)],not_applied=entries,error_reason='retired')))
    summary=await module.load_meeting_summary(31)
    assert summary==dict(topics=[],decisions=['Agreed'],people_mentioned=[person(8)],
                         not_applied=entries)


@pytest.mark.information(12)
def test_all_routes_are_registered_explicitly_once_as_post():
    main=load('main');source=Path(main.__file__).read_text();tree=ast.parse(source)
    registrations=[node for node in ast.walk(tree) if isinstance(node,ast.Call) and
                   isinstance(node.func,ast.Attribute) and node.func.attr=='add_api_route']
    literal_paths=[node.args[0].value for node in registrations if node.args and isinstance(node.args[0],ast.Constant)]
    for _,module,function,route,status,_ in APIS:
        assert literal_paths.count('/'+route)==1
        matches=[registered for registered in main.app.routes if getattr(registered,'path',None)=='/'+route]
        assert len(matches)==1 and matches[0].methods=={'POST'}
        assert matches[0].endpoint is getattr(load('handlers.'+module),function)
        assert matches[0].status_code==status


@pytest.mark.information(12)
def test_sql_modules_are_leaves_and_handlers_contain_no_sql():
    for module in SQL:
        tree=ast.parse(Path(load('utils.db.'+module).__file__).read_text())
        for node in ast.walk(tree):
            if isinstance(node,ast.ImportFrom):
                assert not (node.module or '').startswith(('handlers','utils.information','utils.db','main'))
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute):
                assert node.func.attr not in {'connection','commit','rollback'},'DB helper took connection ownership'
                if isinstance(node.func.value,ast.Name) and node.func.value.id=='connection':
                    assert node.func.attr!='close'
    for name in {'organizations','members','tasks','meetings','users'}:
        tree=ast.parse(Path(load('handlers.'+name).__file__).read_text())
        definitions=[node for node in tree.body if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))]
        expected={item[2] for item in APIS if item[1]==name}
        assert expected <= {node.name for node in definitions}
        assert {node.name for node in definitions} <= expected | ({'handle_generate_meeting_summary'} if name=='meetings' else {'handle_create_user','handle_login_user','handle_logout_user'} if name=='users' else set())
        assert all(isinstance(node,ast.AsyncFunctionDef) for node in definitions)
        assert not any(isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr in {'execute','executemany'} for node in ast.walk(tree))


@pytest.mark.information(1)
def test_verifier_uses_session_query_without_removing_user_query():
    from types import ModuleType
    users=load('utils.db.users');verify=load('utils.verify.verify')
    from session_support import load as session_module
    sessions=session_module('utils.db.sessions')
    assert any(value is sessions.load_session or (isinstance(value,ModuleType) and value is sessions) for value in vars(verify).values())
    assert callable(users.check_user)
    assert not (Path(__file__).resolve().parents[1]/'utils/db/common.py').exists()
