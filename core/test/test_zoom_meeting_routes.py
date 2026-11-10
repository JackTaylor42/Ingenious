"""Explicit route and lifespan integration for the planned Zoom surface."""
import pytest

from test_lifetime import lifetime
from zoom_support import function, load

ROUTES=[
    pytest.param('handle_check_zoom_meeting','check',200,marks=pytest.mark.zoom(9)),
    pytest.param('handle_add_zoom_meeting','add',201,marks=pytest.mark.zoom(9)),
    pytest.param('handle_zoom_meeting_sessions','sessions',200,marks=pytest.mark.zoom(10)),
    pytest.param('handle_zoom_meeting_transcript','transcript',204,marks=pytest.mark.zoom(11)),
]


@pytest.mark.integration
@pytest.mark.parametrize('name,suffix,status',ROUTES)
def test_meeting_route_registration_uses_explicit_handler(name,suffix,status):
    handler=function(load('handlers.zoom'),name)
    routes=[r for r in load('main').app.routes if getattr(r,'path',None)=='/zoom/meeting/'+suffix]
    assert len(routes)==1 and routes[0].endpoint is handler
    assert routes[0].methods=={'POST'} and routes[0].status_code==status


@pytest.mark.zoom(11)
async def test_lifespan_initializes_meeting_guards_separately_from_chat(lifetime):
    main=lifetime.module
    async with main.lifespan(main.app):
        assert main.app.state.meeting_guards=={} and main.app.state.chat_guards=={}
        assert main.app.state.meeting_guards is not main.app.state.chat_guards
        main.app.state.meeting_guards[31]='meeting-owner'
        assert main.app.state.chat_guards=={}
