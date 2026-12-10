# Free alternatives and ASC direction

Research date: 2026-12-10. Ranked by relevance to ASC's Windows-first iPhone gaming/streaming work, not by benchmark results. These are published project capabilities, not phone tests performed by ASC.

| Rank | Project | Why it matters | Boundaries |
|---|---|---|---|
| 1 | [iPhoneMirror](https://github.com/RayrenSX/iPhoneMirror) | Free GPL-3.0-only Windows iPhone/iPad USB and AirPlay capture, audio, independent preview, recording and streaming. Strongest candidate for evaluating the USB capture path. | Stable and preview feature sets differ. Drivers and per-device setup remain necessary. Virtual camera has Windows-version requirements. |
| 2 | [UxPlay](https://github.com/FDH2/UxPlay) | Free GPL AirPlay receiver and ASC's current engine. Linux/macOS/Windows paths; recent versions include recording and forwarding facilities. | Requires a native runtime and media components. It does not supply DouWan-style direct USB capture by itself. |
| 3 | [Mirrorlab](https://github.com/SimonDaBoss/mirrorlab) | Free Windows Android/iPhone interface documenting USB/AirPlay capture, audio recording and clean OBS capture windows. Illustrates separating controls from capture. | A newer project. Its application and native helpers have different licenses. iPhone capture is view-only; Android control features must not be advertised as iPhone control. |

Sources: each project's README and third-party notices. Mirrorlab documents use of iPhoneMirror's USB implementation and UxPlay; these are related implementations, not three independently developed protocol stacks. [Mirrorlab third-party details](https://github.com/SimonDaBoss/mirrorlab/blob/main/THIRD_PARTY.md).

The new USB references improve feasibility compared with investigating an undocumented transport from scratch. They do not establish working integration into ASC or eliminate native driver/device testing.

## Implementation approach

Use DouWan as a reference for tasks and usability, without copying proprietary code, assets, branding, or unverified performance claims. Keep ASC's identity. Evaluate open-source components under their licenses, preserving notices and corresponding source where required. Do not redistribute downloaded driver payloads as an ASC product before auditing their licenses, provenance, signatures, and recovery behavior.

Preserve the existing unlimited, watermark-free mirroring promise. Proposed commercial value is a managed creator workflow: microphone mixing, annotations, recording recovery, session presets and direct-stream setup. ₹399/year is a price hypothesis to validate, not a current checkout or a restriction added to existing features. Avoid unlimited cloud video relay/storage or individual support commitments at that price.

## Optimize against measurements

Compare ASC, DouWan and selected free tools on the same phone, PC, cable and network. Record actual input-to-display delay, long-session frame pacing, audio drift, CPU/RAM use, connection time, and disconnect recovery. Use an external high-frame-rate recording or a shared clock for latency measurements; the requested FPS and receiver log timestamps are not end-to-end latency measurements. Do not advertise ASC as faster until measurements support it.
