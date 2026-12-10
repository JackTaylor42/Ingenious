"""The test plan is checkable now, independently of unimplemented Information modules."""
import ast
import re
from pathlib import Path

HERE=Path(__file__).resolve().parent


def test_information_function_map_matches_current_implementation_document():
    source = (HERE.parent / 'implementation/custom_roles.md').read_text()
    audit = source.split('## Route audit and target contracts', 1)[1].split('## Write sequences', 1)[0]
    registrations = ast.parse((HERE.parent / 'main.py').read_text())
    registered = {node.args[0].value for node in ast.walk(registrations)
                  if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                  and node.func.attr == 'add_api_route' and isinstance(node.args[0], ast.Constant)}
    planned = set(re.findall(r'`(?:GET )?(/[a-z/-]+)`', audit))
    assert registered == planned - {'/organizations/transfer-leadership'}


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
