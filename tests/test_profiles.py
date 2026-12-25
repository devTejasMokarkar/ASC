import unittest
from unittest.mock import patch
from asc.backend import Settings
from asc.profiles import apply_profile, profile_for


class ProfileTests(unittest.TestCase):
    @patch('asc.platforms.shutil.which', return_value='/engine')
    def test_gaming_command_and_preserved_preferences(self, _):
        previous = Settings(name='My setup', pin=False, audio=False, engine='/custom/uxplay', auto_prepare=True, compatibility_video=False)
        gaming = apply_profile(previous, 'Game')
        self.assertEqual((gaming.resolution,gaming.fps,gaming.low_latency),('1280x720','60',True))
        command = gaming.command()
        self.assertEqual(command[-2:], ['-vsync','no'])
        self.assertIn('-as',command)
        for key in ('name','pin','audio','engine','auto_prepare','compatibility_video'):
            self.assertEqual(getattr(gaming,key),getattr(previous,key))
        self.assertFalse(previous.low_latency)
        watch = apply_profile(gaming, 'Watch')
        self.assertNotIn('-vsync',watch.command())
        self.assertEqual(profile_for(watch),'Watch')

    def test_custom_and_presentation(self):
        self.assertEqual(profile_for(Settings(resolution='1280x720',fps='30')),'Custom')
        present = apply_profile(Settings(),'Present')
        self.assertEqual(profile_for(present),'Present')
        self.assertEqual(present.fps,'30')
        with self.assertRaises(ValueError):apply_profile(Settings(),'Ultra zero latency')

    @patch('asc.platforms.shutil.which', return_value='/engine')
    def test_ultra_profile_is_lower_resolution_and_low_latency(self, _):
        ultra = apply_profile(Settings(), 'Ultra')
        self.assertEqual((ultra.resolution, ultra.fps, ultra.low_latency), ('960x540', '60', True))
        self.assertEqual(ultra.command()[-2:], ['-vsync', 'no'])
        self.assertEqual(profile_for(ultra), 'Ultra')
