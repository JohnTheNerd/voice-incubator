"""Local integration between preparation, HA room routing and the generic agent."""
import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from voice_incubator.engine import Decision, Satellite
from voice_incubator.hass import HassError
from voice_incubator.server import Call, Options, Session

from ha_app.app import LocalApp


@pytest.fixture
def app(tmp_path):
    with patch("voice_incubator.server.WakeVerifier"):
        app = LocalApp(Options(data_dir=tmp_path, speaker_id=False))
    return app


@pytest.mark.parametrize("agent", ["conversation.test_a", "conversation.test_b"])
def test_ha_agent_prepare_only(app, agent):
    async def run():
        peer = Session("one", "localhost", 6055, call=Call(0, "manual"), satellite="bench")
        app.agent.configure(agent, 300)
        app.hass.call = AsyncMock()
        await app._event(peer, "listening")
        await asyncio.gather(*app._tasks)
        assert app.hass.call.call_args.args[0] == {
            "type": "conversation/prepare",
            "agent_id": agent,
            "language": "en",
        }

    asyncio.run(run())


def test_shared_agent_uses_the_calling_device_and_room_history(app):
    async def run():
        requests = []
        agent = "conversation.house"
        app.agent.configure(agent, 300)
        app.hass.call = AsyncMock()

        async def subscribe(request, handler):
            requests.append(request)
            handler(
                {
                    "type": "result",
                    "result": {
                        "conversation_id": f"turn-{len(requests)}",
                        "response": {"speech": {"plain": {"speech": "ok"}}},
                    },
                }
            )
            return len(requests), None

        app.hass.subscribe_result = subscribe
        app.hass.unsubscribe = AsyncMock()
        room_a = Satellite("one", "Room A", area_id="room_a", device_id="device-a")
        room_b = Satellite("two", "Room B", area_id="room_b", device_id="device-b")
        for sat in (room_a, room_b, room_a):
            peer = Session(sat.key, "localhost", 6055, call=Call(0, "manual"), satellite=sat.key)
            app._prepare_agent(peer.call)
            with patch.object(app, "satellite", return_value=sat):
                await app._event(peer, "listening")
            await asyncio.gather(*app._tasks)
            assert app.hass.call.call_args.args[0] == {
                "type": "call_service",
                "domain": "local_openai",
                "service": "prepare_prompt",
                "service_data": {"agent_id": agent, "language": "en", "source_device_id": sat.device_id},
            }
            await app._ask_agent(Decision({"transcript": "hello"}), sat, False, None, agent)

        assert app.hass.call.await_count == 3
        assert [r["device_id"] for r in requests] == ["device-a", "device-b", "device-a"]
        assert [r.get("conversation_id") for r in requests] == [None, None, "turn-1"]

    asyncio.run(run())


@pytest.mark.parametrize(
    "problem",
    [HassError("not_found: missing"), HassError("home_assistant_error: Unauthorized"), TimeoutError()],
)
def test_compatibility_without_duplicate_inference(app, problem):
    async def run():
        app.hass.call = AsyncMock(side_effect=[problem, None])
        await app._prepare_ha("conversation.house", "room_b")
        kinds = [c.args[0]["type"] for c in app.hass.call.await_args_list]
        assert kinds == (
            ["call_service"]
            if not str(problem).startswith("not_found:")
            else ["call_service", "conversation/prepare"]
        )

    asyncio.run(run())
