# Contributing

ASC is GPL-3.0-only. Contributions use the same license. Run `python -m unittest discover -s tests -v` from the repository root. Linux desktop integration checks use `python3 tests/gui_smoke.py` and simulated phone/USB states. Run the GUI from source with `./run.sh`, `run.bat`, or `./run.command`.

A passing unit test does not establish working AirPlay on an OS. For platform reports, include computer OS, architecture, display server, UxPlay and GStreamer versions, iPhone/iOS version, discovery, pairing, video, audio, rotation, disconnect/reconnect, and stop/restart results. Remove private codes and device identifiers from logs.

Keep the core dependency-free and the guide simple. Discuss protocol or platform changes before large rewrites. Website source is in `site/`; run `python3 site/build.py` to regenerate static pages after editing its content or assets.
