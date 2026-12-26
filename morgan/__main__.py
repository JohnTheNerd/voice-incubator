"""Reuse the complete upstream CLI, substituting only its app constructor."""

import asyncio

from voice_incubator import __main__ as cli

from .app import LocalApp

if __name__ == "__main__":
    cli.VoiceIncubatorApp = LocalApp
    try:
        asyncio.run(cli.main())
    except KeyboardInterrupt:
        pass
