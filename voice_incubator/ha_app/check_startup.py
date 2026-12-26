"""Run inside a disposable test image with networking off and no mounted data."""

import json
import os
import runpy
import sys
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from ha_app.app import LocalApp

service = Path("/etc/s6-overlay/s6-rc.d/voice_incubator/run")
assert os.access(service, os.X_OK) and "exec python3 -m ha_app.haos " in service.read_text()
os.environ["SUPERVISOR_TOKEN"] = "offline-test"
data = Path("/data")
data.mkdir(exist_ok=True)
options = data / "options.json"
assert not options.exists()
settings = data / "settings.json"


async def check(app):
    app.store.load_extras()
    app.configure_agent()
    assert app.options.host is None and app.options.port == 6055
    if app.store.settings.get("keep_audio"):
        app._discovery = object()
        app._follow = Mock()
        app.follow_addresses()
        followed = [str(call.args[0]) for call in app._follow.call_args_list]
        assert followed == addresses
        app._discovery = None
    assert app.options.http_port == 42017 and app.options.http_allow
    assert app.options.supervisor_token == "offline-test" and app.options.wyoming_port == 0
    assert app.options.wake_words_dir == Path("/config/wake_words")
    if app.store.settings.get("keep_audio"):
        assert app.agent.agent_id == "conversation.example"
        voice = app.satellite("test").voice
        assert voice.stt == "stt.example" and voice.tts == "tts.example"
        assert voice.tts_over_call
    else:
        assert not {"stt", "tts", "agent"}.intersection(json.loads(settings.read_text()))
    assert "hey_morgan_take_3" in app.satellite_wake_words("test")
    assert (data / "timer-finished.flac").is_file()
    print("Upstream discovery, providers, custom timer and wake word OK")


addresses = ["192.0.2.19", "192.0.2.20"]
for previous in ({}, {"pe_host": "192.0.2.19", "prewarm": True}, {"pe_host": "auto"}):
    sys.argv = ["app", "--data-dir", "/data", "--http-port", "42017"]
    options.write_text(json.dumps({"language": "en", "wyoming_port": 0, **previous}))
    with (
        patch.object(LocalApp, "start", check),
        patch.object(LocalApp, "run_forever", AsyncMock()),
        patch.object(LocalApp, "stop", AsyncMock()),
    ):
        runpy.run_module("ha_app.haos", run_name="__main__")
    if "satellite_addresses" not in json.loads(settings.read_text()):
        settings.write_text(
            json.dumps(dict(
                json.loads(settings.read_text()), keep_audio=True, satellite_addresses=addresses,
                agent="conversation.example", stt="stt.example", tts="tts.example", tts_over_call=True,
            ))
        )
    else:
        assert json.loads(settings.read_text())["keep_audio"]
print("Restart preserved edits")
