import ast
import re
from pathlib import Path

import pytest

CORE=Path(__file__).resolve().parents[1]
CONTRACTS={
    'main.py':{'lifespan'},
    'harness/runners.py':{'load_runners','order_runners'},
    'handlers/chat.py':{'handle_chat','parse_chat_input','process_api_http_error','lock_user','release_user',
                        'run_agent','sse_frontend','save_model_response','cleanup_request'},
    'harness/agent.py':{'build_agent','build_tools','restore_history','repair_terminal_invalid_calls','select_current_messages'},
    'harness/toolbox.py':{'get_weather'},
    'db/common.py':{'check_user'},
    'db/harness_db.py':{'save_request','load_user_messages','save_messages','db_message','tool_error_description'},
}


@pytest.mark.parametrize('filename',CONTRACTS)
def test_planned_public_functions_exist(filename):
    path=CORE/filename
    assert path.is_file(),f'Implementation is pending: {path.relative_to(CORE)}'
    tree=ast.parse(path.read_text())
    functions={n.name for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
    assert CONTRACTS[filename]<=functions


def test_test_plan_covers_the_current_catalog():
    source=(CORE/'harness/implementation.md').read_text()
    section=source[source.index('## Production function catalog'):source.index('## Feature implementation')]
    names=set(re.findall(r'^\| ([a-z_]\w*) \|',section,re.M))
    assert names==set.union(*CONTRACTS.values())
    plan=(Path(__file__).parent/'plan.md').read_text()
    assert all(f'| {name} |' in plan for name in names)
