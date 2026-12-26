"""Only the satellite answering a verified wake plays the listening sound."""

import asyncio
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from voice_incubator.engine import Satellite
from voice_incubator.protocol import Message
from voice_incubator.server import Call, Session, VoiceIncubatorApp, WakeVerdict


def setup_call():
    app = object.__new__(VoiceIncubatorApp)
    app._tasks = set()
    app.agent = SimpleNamespace(agent_id=None)
    app.speech = SimpleNamespace(sound=AsyncMock(return_value=bytes(320)))
    app._send = AsyncMock()
    call = Call(0, "example", verified=True)
    peer = Session("one", "localhost", 6055, satellite="one", call=call)
    room = Satellite("one", "Room A", settings={"sounds": True, "instrument": "harp", "pitch": "C5"})
    return app, peer, call, room


def test_only_the_winner_plays_the_listening_sound():
    async def run():
        for accepted, wins in ((False, False), (True, False), (True, True)):
            app, peer, call, room = setup_call()
            app.engine = None
            app.satellite = Mock(return_value=room)
            app._verify_wake = AsyncMock(return_value=WakeVerdict(accepted, None))
            app.arbiter = SimpleNamespace(answers=AsyncMock(return_value=wins))
            app._answered_elsewhere = AsyncMock()
            app._wake_rejected = AsyncMock()
            app._measure_wake = app._place_split = app._start_kaldi = Mock()
            app._check_speaker_due = app._ask_if_due = Mock()
            app.end_of_speech = app.identifies = Mock()
            with patch("voice_incubator.server.Endpointer") as endpoint:
                endpoint.return_value.process.return_value = False
                await app._verify(peer, call)
            await asyncio.gather(*app._tasks)
            if wins:
                app.speech.sound.assert_awaited_once_with("listening", "harp", "C5")
                app._send.assert_awaited_once_with(peer, Message.AUDIO_OUT, bytes(320))
            else:
                app.speech.sound.assert_not_called()

    asyncio.run(run())


def test_wake_chime_respects_quiet_calls_and_cancellation():
    async def run():
        for reason in ("off", "night", "manual", "stop", "follow_up", "ring", "dry"):
            app, peer, call, room = setup_call()
            room.settings["sounds"] = reason != "off"
            if reason == "night":
                room = replace(room, night=True)
            call.wake_word = reason
            call.interrupted_ring = reason == "ring"
            call.record = SimpleNamespace(dry_run=reason == "dry")
            app._wake_chime(peer, call, room)
            await asyncio.gather(*app._tasks)
            app.speech.sound.assert_not_called()

        for finished in (True, False):
            app, peer, call, room = setup_call()
            app._wake_chime(peer, call, room)
            call.finished = finished
            if not finished:
                peer.call = None
            await asyncio.gather(*app._tasks)
            app._send.assert_not_called()

    asyncio.run(run())
