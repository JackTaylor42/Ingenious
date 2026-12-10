import ast
import re
from pathlib import Path

import pytest

CORE=Path(__file__).resolve().parents[1]
CONTRACTS={
    'main.py':{'lifespan','process_api_http_error','handle_unexpected_error'},
    'utils/common/credential.py':{'validate_api_request'},
    'utils/harness/runners.py':{'load_runner'},
    'handlers/chat.py':{'handle_chat','parse_chat_input','lock_user','release_user',
                        'run_agent','sse_frontend','save_model_response','cleanup_request'},
    'utils/harness/agent.py':{'build_agent','restore_history','repair_terminal_invalid_calls','select_current_messages','db_message','tool_error_description'},
    'utils/harness/toolbox.py':{'build_tools'},
    'utils/db/users.py':{'check_user'},
    'utils/db/harness_db.py':{'load_user_messages','save_messages'},
}


@pytest.mark.parametrize('filename',CONTRACTS)
def test_planned_public_functions_exist(filename):
    path=CORE/filename
    assert path.is_file(),f'Implementation is pending: {path.relative_to(CORE)}'
    tree=ast.parse(path.read_text())
    functions={n.name for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
    assert CONTRACTS[filename]<=functions


def test_test_plan_covers_the_current_catalog():
    source=(CORE/'implementation/server_chat.md').read_text()
    section=source[source.index('## Production function catalog'):source.index('## Feature implementation')]
    names=set(re.findall(r'^\| ([a-z_]\w*) \|',section,re.M))
    # The plan retains the former parser name; its contract now belongs to validate_api_request.
    current_names={'validate_api_request' if name=='parse_api_request' else name
                   for name in names if name != 'get_weather'}
    assert current_names==set.union(*CONTRACTS.values())
    plan=(Path(__file__).parent/'plan.md').read_text()
    assert all(f'| {name} |' in plan for name in names - {'get_weather'})
