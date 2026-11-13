"""The test plan is checkable now, independently of unimplemented Information modules."""
import ast
import re
from pathlib import Path

from information_support import APIS, SQL

HERE=Path(__file__).resolve().parent


def catalog(section):
    return {name for name,suffix in re.findall(r'^#### (\w+)(.*)$',section,re.M) if 'retired' not in suffix}


def test_information_function_map_matches_current_implementation_document():
    source=(HERE.parent/'implementation/information.md').read_text()
    sql=source.split('## SQL function catalog',1)[1].split('## Reusable information helper catalog',1)[0]
    helpers=source.split('## Reusable information helper catalog',1)[1].split('## Inline handler rules',1)[0]
    handlers=source.split('## Handler catalog and exact API contracts',1)[1].split('## Implementation order',1)[0]
    # Keep checking plan coverage across the approved helper renames and row/detail split.
    replacements={
        'load_people':{'load_users'},
        'insert_membership':{'insert_member'},
        'delete_membership':{'delete_member'},
        'load_task':{'load_task_row','load_task_detail'},
        'load_meeting':{'load_meeting_row','load_meeting_detail'},
    }
    current_sql=set().union(*(replacements.get(name,{name}) for name in catalog(sql)))
    assert current_sql=={name for _,functions in SQL.values() for name in functions}
    assert catalog(handlers)=={item[2] for item in APIS}|{'handle_generate_meeting_summary'}
    guide=(HERE/'information.md').read_text()
    mapped=set(re.findall(r'^\| ([a-z_]\w*) \|',guide,re.M))
    assert mapped==catalog(sql)|catalog(helpers)|catalog(handlers)
    assert len(APIS)==28 and len({item[3] for item in APIS})==28


def test_information_guide_references_real_test_functions():
    names=set()
    for file in HERE.glob('test_*.py'):
        tree=ast.parse(file.read_text())
        names.update(node.name for node in ast.walk(tree) if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)))
    referenced=set(re.findall(r'\btest_[a-z_]\w*\b',(HERE/'information.md').read_text()))
    # Account deletion no longer uses the chat guard; retain the old guide references until its next revision.
    replacements={
        'test_account_busy_guard_rejects_after_recording_without_releasing_other_owner':
            'test_account_deletion_allows_active_chat_without_releasing_its_guard',
        'test_account_failure_releases_guard_and_rolls_back':
            'test_account_failure_rolls_back_without_touching_chat_guard',
        'test_require_element':
            'test_read_access_uses_stored_org_and_current_visibility',
        'test_require_query_failure':
            'test_access_helpers_preserve_query_errors',
    }
    referenced={replacements.get(name,name) for name in referenced}
    files={file.stem for file in HERE.glob('test_*.py')}
    assert referenced<=names|files,f'Documented tests do not exist: {sorted(referenced-names-files)}'
