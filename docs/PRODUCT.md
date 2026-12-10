# ASC product direction

## What should make someone choose ASC?

Proposed positioning: **the screen mirroring app that helps you connect—and helps you recover when you cannot.** Being free and open source is a product commitment, but other tools already provide this. Win through a complete, understandable task, with clear states and useful recovery steps.

Research checked December 10, 2026:

- [UxPlay](https://github.com/FDH2/UxPlay) already provides AirPlay reception, audio, quality options, and MP4 recording in supported newer versions.
- [AirPlay Receiver](https://github.com/crash101g/airplay-receiver) already describes a Linux GTK4 interface, simple installation, and no cloud/account requirement.
- [UxPlay Desktop](https://github.com/jorjanion/uxplay-desktop) already describes a free, open-source Windows receiver with a graphical interface.

These sources rule out “first free GUI” as an honest claim. They do not prove that any proposed feature below is exclusive. Validate the experience with real users and a broader comparison before marketing uniqueness.

## Prioritized differentiators

| Priority | Feature | User benefit | Scope and proof needed |
|---|---|---|---|
| 1 | Guided connection recovery | Explain missing components and next actions instead of leaving users with a terminal error. | Initial dependency checker ships in 0.2. Next: detect known engine failures, check discovery independently, offer targeted instructions, and re-check. Never change firewall rules automatically. |
| 2 | Presentation mode | Let teachers and mobile app demonstrators prepare one clean sharing view. | Hide ASC controls, provide a clear stop action, optional user-drawn overlays, and a preflight checklist. Screen integration is required; not shipped. |
| 3 | Compatibility notes users can trust | Tell users what worked on their OS/iOS combination. | Publish a tested matrix by engine version; allow opt-in, reviewed, redacted reports. Requires actual device testing, not a fabricated score. |
| 4 | Android and iPhone in one calm workflow | One app when a classroom or team has mixed phones. | Add an isolated scrcpy/ADB adapter. Keep supported features explicit for each platform. Android control does not imply iOS control. |
| 5 | Practical recording workflow | Save a demonstration with a useful name and location. | Probe engine capabilities before offering MP4 recording, show when recording really starts, and verify final files. Basic recording alone is already available upstream. |
| 6 | Portable setup profiles | Carry classroom or demo preferences between computers. | Human-readable import/export with validation; exclude pairing secrets and absolute executable paths by default. |

Recommended first bet: **guided recovery**, followed by **presentation workflows**. Neither needs a cloud account or heavy AI dependency. Avoid adding all of these to the home screen.

## Already delivered in 0.3

- Guided connection steps with a phone illustration and Next/Back controls. A centered maximum-width layout and overflow-only scrolling work across compact and maximized windows.
- Optional USB detection and trust requests through libimobiledevice, with bounded retries, cancellation, and declined-trust handling. This does not implement USB video.
- Opt-in receiver preparation on launch or after USB trust. Device-side Screen Mirroring remains a manual step.
- Plain connection steps; Preferences and Help replace a technical sidebar.
- Read-only, asynchronous checks for the engine and selected GStreamer components, with unknown states when inspection cannot run.
- Honest separation of a running receiver process from a confirmed device connection or live stream.
- Short button and switch transitions with persistent Reduce motion.
- Original brand mark, light visual system, open-source license, and no commercial gates.

## Release criteria for real users

0.3 remains a Linux preview. Before a stable public release:

1. Complete end-to-end tests with real iPhones and iPads across the chosen OS/engine support matrix, including disconnects, sleep, network loss, and repeated sessions.
2. Package a reproducible Linux release with dependency checks, uninstall instructions, and upstream license notices. Evaluate Flatpak discovery constraints before promising a single-file download.
3. Test keyboard use, large fonts, reduced motion, and screen-reader access; measure CPU use at idle and while streaming instead of publishing estimates.
4. Ask five people unfamiliar with UxPlay to connect without assistance. Observe where they stop. Improve those steps before adding more settings.
5. Publish support boundaries and a small issue template with OS, engine version, expected behavior, and a log-redaction reminder.

Proposed evaluation targets—not measured claims: four out of five users complete first connection unaided when dependencies are installed; a missing component always has an actionable message; no continuous animation work runs while idle; no account or internet access is needed after setup.
