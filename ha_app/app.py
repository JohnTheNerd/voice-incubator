"""Deployment-only bridge for HA device context. No changes to the upstream PRs."""
import logging

from voice_incubator.hass import HassError
from voice_incubator.server import VoiceIncubatorApp

LOG = logging.getLogger(__name__)


class LocalApp(VoiceIncubatorApp):
    def _prepare_agent(self, call):
        # The generic hook has no session. Prepare exactly once from _event below.
        pass

    async def _event(self, session, event_type, **data):
        call = session.call
        if event_type == "listening" and call and not (call.record and call.record.dry_run):
            agent = call.follow_up.agent if call.follow_up else self.agent.agent_id
            if agent:
                self._spawn(self._prepare_ha(agent, self.satellite(session.satellite).device_id))
        await super()._event(session, event_type, **data)

    async def _prepare_ha(self, agent, device_id):
        # Core's conversation/prepare accepts language alone. Use the winning
        # session's registry ID when the optional HA action is available.
        try:
            if device_id and agent.startswith("conversation."):
                try:
                    await self.hass.call(
                        {
                            "type": "call_service",
                            "domain": "local_openai",
                            "service": "prepare_prompt",
                            "service_data": {
                                "agent_id": agent,
                                "source_device_id": device_id,
                                "language": self.language.code,
                            },
                        },
                        timeout=5,
                    )
                    return
                except HassError as exc:
                    # Only retry when HA rejected the action before execution.
                    if str(exc).partition(":")[0] != "not_found":
                        raise
                    LOG.debug("Falling back to conversation/prepare: %s", exc)
            await self.hass.call(
                {"type": "conversation/prepare", "agent_id": agent, "language": self.language.code}, timeout=5
            )
        except (HassError, ConnectionError, OSError, TimeoutError) as exc:
            LOG.debug("Agent preparation unavailable: %s", exc)

    async def _take_cloud(self):
        """This entry point never auto-selects Cloud on first HA connection."""
