import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from asc.backend import Settings, config_path
from asc.platforms import video_arguments, find_engine, receiver_environment


class PlatformTests(unittest.TestCase):
    def test_platform_video_modes_and_old_linux_preferences(self):
        for platform, sink in [('win32','d3d11videosink'), ('darwin','osxvideosink'), ('linux','ximagesink')]:
            with patch('sys.platform', platform), patch.dict(os.environ, {'WAYLAND_DISPLAY':'','DISPLAY':':1'}), patch('asc.platforms.shutil.which', return_value='/engine'):
                command = Settings(compatibility_video=True).command()
                self.assertEqual(command[command.index('-vs')+1], sink)
                self.assertEqual(Settings().compatibility_video, platform == 'linux')
                self.assertEqual(video_arguments(False), [])

    def test_native_wayland_does_not_force_x11(self):
        with patch('sys.platform','linux'), patch.dict(os.environ, {'WAYLAND_DISPLAY':'wayland-0','DISPLAY':''}):
            self.assertEqual(video_arguments(True)[-1], 'waylandsink')

    def test_platform_config_paths_and_explicit_override(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'ASC_CONFIG_DIR':'','APPDATA':tmp,'XDG_CONFIG_HOME':tmp}):
            with patch('sys.platform','win32'):
                self.assertEqual(config_path(), Path(tmp)/'ASC'/'settings.json')
            with patch('sys.platform','darwin'), patch('pathlib.Path.home',return_value=Path(tmp)):
                self.assertEqual(config_path(), Path(tmp)/'Library'/'Application Support'/'ASC'/'settings.json')
            with patch.dict(os.environ, {'ASC_CONFIG_DIR':tmp}):
                self.assertEqual(config_path(), Path(tmp)/'settings.json')

    def test_invalid_explicit_engine_never_falls_back(self):
        with patch('asc.platforms.shutil.which',return_value=None):
            with self.assertRaises(FileNotFoundError):
                find_engine('/missing/custom-engine')

    def test_existing_but_non_executable_engine_reports_the_real_problem(self):
        # Regression: a real file that just isn't +x made shutil.which()
        # return None (its own X_OK check fails), which was misreported as
        # "not found" instead of "found, but not executable".
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'uxplay'
            path.write_text('not actually executable')
            with patch('asc.platforms.shutil.which', return_value=None):
                with self.assertRaisesRegex(FileNotFoundError, 'not executable'):
                    find_engine(str(path))

    def test_runtime_environment_keeps_host_path(self):
        with patch.dict(os.environ, {'PATH':'original-path'}):
            environment = receiver_environment('/my/runtime/bin/uxplay')
            self.assertTrue(environment['PATH'].endswith(os.pathsep+'original-path'))
            self.assertEqual(os.environ['PATH'],'original-path')
