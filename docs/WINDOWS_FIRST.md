# Windows-first gaming and streaming milestone

User priority selected on 2026-12-10: **Windows first — gaming/streaming users**. The public 0.6.0 Linux package remains a preview; this work does not change its platform claims or begin charging users.

## Implemented in the development source

- Watch/Game/Present presets in Settings. They change only requested resolution, FPS and timestamp synchronization. Other preferences and an active receiver session remain unchanged.
- Game requests 720p/60 FPS and the engine's lower-delay mode. Actual FPS/latency are not guaranteed; picture and sound may drift. Play on the phone while capturing the laptop output.
- Windows component checks look beside the selected receiver for GStreamer inspection tools and check the selected compatibility video output. Child checks use the receiver's runtime environment without an extra console.
- Windows native GUI smoke testing is included in CI in addition to unit checks.

## Next milestones and evidence required

| Stage | Deliverable | Acceptance evidence |
|---|---|---|
| USB feasibility | A pinned, reviewed native capture helper with an adapter independent of ASC UI | Real Windows iPhone video and PCM audio; disconnect/stop restores ordinary device access; no automatic driver changes |
| Windows distribution | Runtime and codec packaging plus a guided, recoverable driver setup | Clean Windows VM install/uninstall; no user dependency hunting; actual iPhone setup on a physical PC |
| Streaming basics | Independent capture surface, rotation handling, game/microphone mixer, local recording | OBS captures only intended content; recording survives a disconnected phone; long-session audio stays aligned |
| Paid workflow | Saved layouts, annotations, organized/recoverable recordings, optional single-destination streaming | Independent users complete and repeat a session; willingness to pay ₹399/year is measured |

## Reviewed USB reference

Mirrorlab revision `40fe5e1dc42395a5760eeae5a0f600bf5e8810c9` documents an independent GPL native helper using iPhoneMirror sources pinned at `31acd8a78e7038d46c7e1a6ee987b9035cf36dde`. Its native helper receives QuickTime USB video/audio and sends framed media to localhost; separate per-device driver preparation is required. The capture helper supports explicit stop for restoration. These are research observations, not code or driver payloads incorporated into ASC.

Native capture, rendering, audio and driver operations must be tested on Windows hardware before connecting them to a user-facing “USB mirror” control. The existing USB trust assistant must continue to say that it does not provide USB video until that stage works. Do not label a portable interface executable as a complete installer when its receiver runtime is missing.

No speed comparison with DouWan has been measured. No USB capture, virtual camera, recording, or direct-stream feature is represented as implemented by the preset update.
