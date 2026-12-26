# Voice Incubator

Add `https://github.com/JohnTheNerd/voice-incubator#ha` under Home Assistant's app
repositories after the first successful workflow run. Install **Voice Incubator**.
The old Local app has separate storage. Note your choices privately, disable its watchdog
and automatic start, and stop it before starting this app. Keep it stopped for rollback.
Recheck your areas, satellite addresses, speech engines, instrument settings and training.
See [app instructions](https://github.com/JohnTheNerd/voice-incubator/blob/house/ha-app/ha_app/DOCS.md).

## Contributions to OHF-Voice/voice-incubator

Each proposal targets main and can be reviewed independently. Open the comparison to review
the current diff and adapt the description before submitting.

- [Prepare the conversation agent while listening](https://github.com/OHF-Voice/voice-incubator/compare/main...JohnTheNerd:voice-incubator:feat/conversation-prepare?expand=1).
  Start Home Assistant conversation preparation in the background after wake arbitration or
  at follow-up. Skip dry runs. No provider-specific logic or new Core requirement.
  Test with `python -m pytest tests/test_agent_prepare.py`.
- [Play Home Assistant TTS over the current satellite call](https://github.com/OHF-Voice/voice-incubator/compare/main...JohnTheNerd:voice-incubator:feat/call-audio?expand=1).
  Offer an opt-in route for mono 16-bit WAV. Resample incrementally and reuse the open audio stream.
  Ordinary media players keep the existing route. Verify boundaries, fallback and time to first audio
  with `python -m pytest tests/test_call_audio.py`. Measure with a real satellite before submitting.
- [Play the listening cue after a verified wake](https://github.com/OHF-Voice/voice-incubator/compare/main...JohnTheNerd:voice-incubator:feat/wake-chime?expand=1).
  Reuse the existing sound settings and the winning room's instrument. Keep silent starts and
  follow-ups quiet. Run `python -m pytest tests/test_wake_chime.py`.
- [Allow a custom timer sound](https://github.com/OHF-Voice/voice-incubator/compare/main...JohnTheNerd:voice-incubator:feat/timer-sound?expand=1).
  Prefer an optional timer-finished.flac file for timers and alarms. Preserve stock fallback on
  missing or invalid audio. Run `python -m pytest tests/test_timer_sound.py`.

## Channel details

Only house/ha-app supplies the public Hey Morgan presets, custom timer asset and the temporary device-aware bridge into Local OpenAI. The ha branch keeps
append-only store history. It reuses the exact Python Git tree of `combined`. The app is built
locally by Supervisor. Its base is the upstream 0.3.12 image. The workflow checks for native
dependency changes and runs a disconnected container startup test on Linux amd64.
When dependencies change, review the new image, update the Dockerfile on house/ha-app
and the matching IMAGE_BASE and version series in .channel/channel.py before publishing.
A new base must contain the same startup layout, wake models and runtime dependencies.
The first version is 0.3.12.9. Source commits are recorded in the app changelog.

## Maintenance

Enable Actions on this fork. Run **Publish Voice Incubator** manually on the default branch to seed the channel.
The workflow also runs daily. Keep the default branch for tooling. The application follows the
upstream default branch directly, including changes between releases. Avoid the GitHub “Sync fork”
reset option because it can delete the workflow.

Work on the individual feature branches. Fetch before editing because the workflow rebases
those branches, which can invalidate approvals on open pull requests. Push a change there,
then run the publishing workflow again or wait for the daily run. Use the most recent remote head as the
starting point. Branches under `house/` carry deployment choices. Keep them out of upstream PRs.

The generated `combined` branch has the actual source and a lock file recording the upstream and
feature commits. It is rebuilt from scratch on each input change. Never edit it directly.
The runner that tests the changes has read access. Only the publishing job has write access.
Git pushes are atomic within each repository and use explicit leases. Changes to a managed
branch during publication can require a rerun. Each repository updates independently.

On a conflict, inspect the failed run. Rebase the affected branch on its upstream base in a
clean worktree, resolve and test, then push with a lease. Rerun the workflow. When a PR lands,
remove it from STACK in .channel/channel.py and adjust the test selection in the workflow
before deleting its branch. Check whether a remaining house change still needs the hook.
GitHub can deny writes that introduce upstream workflow file changes. Review those separately.
Keep schedules enabled on inactive forks. A successful run with unchanged inputs skips a new build.
