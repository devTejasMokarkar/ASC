"""Run from ASC's root: python3 tests/gui_smoke.py (requires a desktop display)."""
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from asc.app import App
from asc.backend import Settings
from asc.widgets import SoftButton, Switch
from asc.usb import UsbAssistant, UsbState


def pump(app, duration=.25, until=None):
    deadline = time.monotonic() + duration
    while time.monotonic() < deadline:
        app.update()
        if until and until():
            return
        time.sleep(.01)
    if until:
        assert until(), 'Timed out waiting for UI state'


def descend(widget):
    for child in widget.winfo_children():
        yield child
        yield from descend(child)


with tempfile.TemporaryDirectory() as temporary:
    os.environ['ASC_CONFIG_DIR'] = temporary
    app = App()
    callbacks = []
    app.report_callback_exception = lambda *args: callbacks.append(args)
    try:
        for size in ['1040x780', '760x600', '1858x1128']:
            app.geometry(size)
            for page in ['Connect', 'Preferences', 'Help', 'Console']:
                app.show(page)
                pump(app, .3)
                assert app.content.winfo_width() <= app.canvas.winfo_width()
                assert app.body.winfo_width() <= (1440 if page == 'Connect' else 1080), 'Content stretches too far'
                if page == 'Connect':
                    if size == '1040x780':
                        assert app.body.winfo_reqheight() <= app.canvas.winfo_height(), 'Default home needs scrolling'
                    assert app.start_button.winfo_rooty() + app.start_button.winfo_height() <= app.canvas.winfo_rooty() + app.canvas.winfo_height(), 'Primary action is not visible'
            app.advanced_open = True
            app.show('Preferences')
            pump(app, .3)
            assert app.canvas.bbox('all')[3] >= app.content.winfo_reqheight()
            app.canvas.yview_moveto(1)
            pump(app, .3)
            save = [w for w in descend(app.content) if isinstance(w, SoftButton) and w.cget('text') == 'Save'][0]
            assert save.winfo_rooty() + save.winfo_height() <= app.canvas.winfo_rooty() + app.canvas.winfo_height() + 2
        switches = [w for w in descend(app.content) if isinstance(w, Switch)]
        assert len(switches) == 6
        first = switches[0]
        first.toggle()
        pump(app)
        assert first.position == float(first.variable.get())
        assert first.job is None
        app.vars['reduced_motion'].set(True)
        first.toggle()
        assert first.position == float(first.variable.get())
        first.event_generate('<Enter>')
        app.show('Connect')  # destroying controls during animation must be safe
        pump(app)
        app.vars['reduced_motion'].set(False)
        for page in ['Help', 'Preferences', 'Connect', 'Pairing', 'Connect']:
            app.show(page)
            pump(app, .025)
        pump(app, .35)
        assert app.outgoing_body is None and app.transition_job is None
        assert app.transition_offset == 0
        assert len([w for w in app.canvas.winfo_children() if w.winfo_class() == 'Frame']) == 1
        app.show('Preferences')
        pump(app, .3)
        button = app.save_button
        width = button.cget('width')
        button.confirm('Saved', 100)
        button.confirm('Saved', 100)
        pump(app, .2)
        assert button.cget('text') == 'Save' and button.cget('width') == width
        app.vars['pin'].set(False)
        app.vars['name'].set('')
        app.profile_value.set('Game')
        app.select_profile()
        assert app.vars['resolution'].get() == '1280x720'
        assert app.vars['fps'].get() == '60' and app.vars['low_latency'].get()
        assert not app.vars['pin'].get() and app.vars['name'].get() == ''
        assert app.profile_value.get() == 'Game'
        app.vars['fps'].set('30')
        assert app.profile_value.get() == 'Custom'
        app.vars['pin'].set(True)
        app.profile_value.set('Watch')
        app.select_profile()
        assert not app.vars['low_latency'].get()
        app.vars['name'].set('ASC Smoke Test')
        app.save()
        assert Path(temporary, 'settings.json').exists()
        app.show('Help')
        app.run_checks()
        pump(app, 12, lambda: not app.checking)
        assert app.diagnostics
        assert any(c.title == 'Network discovery' and c.state == 'manual' for c in app.diagnostics)
        with patch.object(Settings, 'command', return_value=[sys.executable, '-u', '-c',
                 'import time; print("test receiver ready"); time.sleep(30)']):
            app.show('Connect')
            app.vars['reduced_motion'].set(False)
            for delta in (1, -1, 1, -1):
                app.move_guide(delta)
                pump(app, .02)
            pump(app, .25)
            assert app.step_job is None
            assert app.stage_title.cget('fg') == '#17223a'
            app.vars['reduced_motion'].set(True)
            app.move_guide(-1)
            assert app.step_job is None
            app.toggle()
            pump(app, 2, lambda: any('test receiver ready' in s for s in app.log_lines))
            assert app.status.get() == 'Waiting for device'
            assert app.start_button.cget('text') == 'Next'
            card = app.connect_card
            preview = app.preview
            button = app.start_button
            app.home_action()
            assert app.connect_card is card and app.preview is preview and app.start_button is button
            assert app.guide_step == 1
            app.vars['reduced_motion'].set(False)
            original_position = (button.winfo_rootx(), button.winfo_rooty())
            app.home_action()
            pump(app, .22)
            assert app.step_job is None
            assert original_position == (button.winfo_rootx(), button.winfo_rooty())
            app.move_guide(-1)
            app.home_action()
            assert app.guide_step == 2
            app.home_action()
            assert app.page == 'Pairing'
            app.copy_code()
            assert app.clipboard_get() == app.receiver.pairing_pin
            assert app.copy_code_button.cget('text') == 'Copied'
            app.show('Connect')
            app.vars['reduced_motion'].set(False)
            for delta in (1, -1, 1, -1):
                app.move_guide(delta)
                pump(app, .02)
            pump(app, .25)
            assert app.step_job is None
            assert app.stage_title.cget('fg') == '#17223a'
            app.vars['reduced_motion'].set(True)
            app.move_guide(-1)
            assert app.step_job is None
            app.toggle()
            pump(app, 6, lambda: app.receiver.process is None)
            assert app.status.get() == 'Not connected'
        # USB smoke tests use simulated results; they never request trust on a real phone.
        with patch.object(UsbAssistant, 'scan', return_value=UsbState('trust', 'Tap Trust on your iPhone', 'Approve on the phone.')):
            app.choose_method('usb')
            app.begin_usb()
            pump(app, 2, lambda: app.usb_state.code == 'trust')
            assert app.usb_assistant is not None
        with patch.object(UsbAssistant, 'scan', return_value=UsbState('paired', 'Trusted', 'Continue over Wi-Fi.')), \
             patch.object(App, 'engine_available', return_value=True), \
             patch.object(Settings, 'command', return_value=[sys.executable, '-u', '-c', 'import time; time.sleep(30)']):
            app.vars['auto_prepare'].set(True)
            app.usb_next_scan = 0
            pump(app, 2, lambda: app.usb_state.code == 'paired')
            assert app.receiver.running, 'Trusted device did not prepare the receiver'
            app.toggle()
            pump(app, 6, lambda: app.receiver.process is None)
            app.usb_next_scan = 0
            pump(app, .3)
            assert app.receiver.process is None, 'Stopped receiver restarted without a new trust transition'
            app.vars['auto_prepare'].set(False)
        old_generation = app.usb_generation
        app.show('Preferences')
        assert app.usb_assistant is None
        app.usb_events.put((old_generation, UsbState('denied', 'Stale result', 'Must be ignored.')))
        pump(app, .2)
        assert app.usb_state.code == 'paired'
        app.choose_method('wifi')
        assert not callbacks, callbacks
        print('GUI passed: compact home, scrollable preferences/help, animation cleanup, reduced motion, saved settings, diagnostics, process start/stop.')
    finally:
        if app.receiver.running:
            app.receiver.stop()
            pump(app, 6, lambda: app.receiver.process is None)
        app.destroy()
