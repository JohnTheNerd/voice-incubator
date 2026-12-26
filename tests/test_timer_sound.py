"""A local timer sound takes priority, without affecting call cues."""
import asyncio
from unittest.mock import AsyncMock, Mock

import numpy as np
import soundfile as sf

from voice_incubator.tts import Speech


def test_user_timer_sound(tmp_path):
    async def check():
        path = tmp_path / "timer-finished.flac"
        for mode in ("missing", "invalid", "good"):
            if mode == "invalid":
                path.write_bytes(b"not audio")
            elif mode == "good":
                sf.write(path, np.full(1600, 0.25), 16000)
            speech = Speech(tmp_path / "fake", timer_sound=path)
            speech.use = AsyncMock()
            speech.instruments.load = Mock()
            speech.sounds = AsyncMock(return_value={"heard": b"beep"})
            speech.alarm = b"stock"
            await speech.start()
            audio = await speech.ring()
            assert (audio != b"stock" and len(audio) > 3200) if mode == "good" else audio == b"stock"
            assert await speech.sound("heard") == b"beep"

    asyncio.run(check())
