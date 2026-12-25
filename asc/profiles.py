# SPDX-License-Identifier: GPL-3.0-only
"""Small, explicit receiver presets; these are requests, not performance promises."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    name: str
    resolution: str
    fps: str
    low_latency: bool
    description: str


PROFILES = (
    Profile('Watch', '1920x1080', '60', False,
            '1080p, up to 60 fps. Keeps timestamp synchronization for picture and sound.'),
    Profile('Game', '1280x720', '60', True,
            '720p, up to 60 fps. Requests lower-delay playback; picture and sound may drift. Play on your phone.'),
    Profile('Ultra', '960x540', '60', True,
            '540p, up to 60 fps. The least picture detail, for the shortest possible delay — fast-paced or competitive play.'),
    Profile('Present', '1920x1080', '30', False,
            '1080p, up to 30 fps. A lower frame-rate request for slides and app demonstrations.'),
)


def find_profile(name):
    for profile in PROFILES:
        if profile.name == name:
            return profile
    raise ValueError('Choose Watch, Game, Ultra, or Present.')


def profile_for(settings):
    for profile in PROFILES:
        if (settings.resolution, settings.fps, settings.low_latency) == (profile.resolution, profile.fps, profile.low_latency):
            return profile.name
    return 'Custom'


def apply_profile(settings, name):
    """Return a validated copy, preserving identity, sound, pairing and platform options."""
    from dataclasses import replace
    profile = find_profile(name)
    result = replace(settings, resolution=profile.resolution, fps=profile.fps, low_latency=profile.low_latency)
    result.validate()
    return result
