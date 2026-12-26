# Voice Incubator

This channel follows the tested `combined` branch of JohnTheNerd/voice-incubator.
Updates arrive through the HA app store after GitHub Actions publishes a new version.

## First install

This is a different Supervisor app from a Local installation. It has separate storage.
Record your provider and satellite selections privately. Stop the previous server and
disable its watchdog and automatic start before starting this one. Leave the old
installation intact for rollback. The new app seeds public Hey Morgan models
and the timer sound once. Select your own speech providers and conversation
agent, assign areas and add any satellite addresses. Reconfigure custom preferences
and speaker training if needed. Never run both servers at once.

## Wake confirmation

In Home → Settings → Responses, enable **Sounds**. The PE that wins wake verification plays the existing listening sound using the area's instrument and pitch. Check the area's Sounds override if only one room is silent. Night mode, button starts and timer interruptions stay quiet. The normal follow-up cue plays once as before. The same Sounds setting controls the other call cues.

Update the app in place. No PE firmware change or Core restart is needed.

## Several satellites

Upstream connects to mDNS discoveries and the saved addresses. Enter one host or IP per line. Allow HA to reach the PEs on TCP 6055. This protocol carries plaintext audio and controls. Restrict access to trusted hosts. Discovery can find devices outside the saved list. Disable unwanted satellites in HA. Only one Incubator server should own a PE.

On a verified wake, manual request or follow-up, the app supplies the winning satellite's HA device ID to the Local OpenAI preparation action. When the action or device ID is missing, the app falls back to ordinary HA conversation preparation. A timeout does not trigger a duplicate request.

## HA speech over a call

In **Settings → Listening and speaking**, select your Home Assistant TTS entity,
enable **Stream over satellite call**, then save. The setting defaults to off.
Each satellite can override it under **Output** using **Default**, **On** or **Off**.
Keep **Speak on** set to **This satellite**. An external player always uses normal
Home Assistant playback. Built-in Piper is unaffected.

If you previously selected an entry marked “over call”, select the real entity
again and enable the setting. Check any person and agent overrides as well.

Use a provider delivering mono 16-bit PCM WAV, such as the OpenAI TTS PCM profile with audio streaming enabled. Incubator asks HA for WAV and handles sentence splitting. The app requests a media path through Supervisor, reads audio via Core on host loopback port 8123, and resamples it for the satellite. If Core is unreachable there, the Supervisor fallback can buffer the full sentence. A failed synthesis before audio starts falls back to Piper. An explicitly selected separate media player uses normal HA playback.

Person and agent overrides can change the voice while playback follows the
satellite's output setting. **Sessions → Said → Raw** shows the real engine ID,
`tts_over_call` when used, and the time to first audio.

## Providers

Select Hey Morgan (Take 3), your HA speech-to-text provider with Always run,
your HA TTS provider and the Default voice. Enable prompt warmup on the
Local OpenAI conversation agent. Firmware and Local OpenAI update separately.
