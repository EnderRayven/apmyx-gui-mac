import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'scripts/wrappers')]
from core import resources, wrapper_lite
from core.controllers import updates
import setup_qemu


class MacBundleTests(unittest.TestCase):
    def test_cancel_before_helper_start_finishes_the_dialog(self):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PyQt6.QtWidgets import QApplication
        from PyQt6.QtCore import QProcess
        from ui.wrapper_setup_dialog import WrapperSetupDialog
        app = QApplication.instance() or QApplication([])
        with patch.object(wrapper_lite, 'running', return_value=False):
            dialog = WrapperSetupDialog(45678)
            outcomes = []
            dialog.completed.connect(outcomes.append)
            dialog.reject()
            app.processEvents()
            self.assertTrue(dialog._done)
            self.assertEqual(outcomes, [False])
            self.assertEqual(dialog.process.state(), QProcess.ProcessState.NotRunning)

    def test_qprocess_dialog_handles_secret_prompt_and_cancellation(self):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PyQt6.QtWidgets import QApplication
        from ui.wrapper_setup_dialog import WrapperSetupDialog
        from core import wrapper_control
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / 'fake-helper.py'
            script.write_text('import json,sys\nprint(json.dumps({"event":"prompt","kind":"password"}),flush=True)\n'
                              'answer=json.loads(sys.stdin.readline())\n'
                              'sys.exit(0 if answer.get("value")=="test-only-secret" else 1)\n')
            for accepted in (True, False):
                with patch.object(wrapper_lite, 'command', return_value=[sys.executable, str(script)]), \
                     patch.object(wrapper_lite, 'installed', return_value=True), \
                     patch.object(wrapper_lite, 'running', return_value=False), \
                     patch('ui.wrapper_setup_dialog.QInputDialog.getText', return_value=('test-only-secret', accepted)):
                    dialog = WrapperSetupDialog(45678)
                    outcomes = []
                    dialog.completed.connect(outcomes.append)
                    dialog.show()
                    deadline = time.monotonic() + 8
                    while not dialog._done and time.monotonic() < deadline:
                        app.processEvents()
                        time.sleep(0.01)
                    self.assertTrue(dialog._done)
                    self.assertEqual(outcomes, [accepted])
                    self.assertNotIn('test-only-secret', dialog.progress.toPlainText())
                    dialog.close()
                    wrapper_control.started.pop('applemusicdecrypt', None)

    def test_read_only_bundle_and_writable_user_data_are_separate(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            executable = root / 'Read Only App.app/Contents/MacOS/apmyx'
            with patch.object(sys, 'frozen', True, create=True), patch.object(sys, 'platform', 'darwin'), \
                 patch.object(sys, 'executable', str(executable)), \
                 patch.dict(os.environ, {'APMYX_DATA_DIR': str(root / 'user data')}):
                self.assertEqual(resources.mac_bundle(), executable.parent.parent)
                self.assertEqual(resources.data_dir(), root / 'user data')
                self.assertEqual(wrapper_lite.runtime_dir(), root / 'user data/wrapper-runtime/wrapper-lite-qemu')
                command = wrapper_lite.command('setup', 12340)
                self.assertTrue(command[0].endswith('Contents/Helpers/wrapper-helper/wrapper-helper'))
                self.assertNotIn('python', command[0])
                self.assertIn(str(root / 'user data/wrapper-runtime/wrapper-lite-qemu'), command)
                self.assertIn(str(executable.parent.parent / 'Resources/wrapper/wrapper-lite.zip'), command)
                self.assertFalse(executable.parent.parent.exists())

    @patch.object(updates.sys, 'platform', 'darwin')
    def test_update_never_selects_windows_or_intel_assets(self):
        names = ['apmyx-setup.exe', 'apmyx-windows.zip', 'apmyx-macos-x86_64.dmg', 'apmyx.zip']
        assets = [{'name': name, 'browser_download_url': name} for name in names]
        self.assertIsNone(updates.pick_asset(assets))
        assets.append({'name': 'apmyx-macos-arm64.dmg', 'browser_download_url': 'mac'})
        self.assertEqual(updates.pick_asset(assets)['url'], 'mac')

    def test_gui_credentials_travel_over_stdin_without_echo(self):
        out = io.StringIO()
        password = 'example-test-secret'
        with patch.object(setup_qemu, 'GUI', True), \
             patch.object(sys, 'stdin', io.StringIO(json.dumps({'value': password}) + '\n')), \
             contextlib.redirect_stdout(out):
            self.assertEqual(setup_qemu.prompt('password', 'Password', secret=True), password)
        self.assertNotIn(password, out.getvalue())
        self.assertEqual(json.loads(out.getvalue())['kind'], 'password')
        with patch.object(setup_qemu, 'GUI', True), \
             patch.object(sys, 'stdin', io.StringIO('{"cancel": true}\n')), \
             contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(setup_qemu.SetupError, 'cancelled'):
                setup_qemu.prompt('email', 'Email')

    def test_explicit_qemu_path_and_firmware_work_without_path(self):
        with tempfile.TemporaryDirectory() as folder:
            binary = Path(folder) / 'tools/bin/qemu-system-x86_64'
            binary.parent.mkdir(parents=True)
            binary.touch()
            binary.chmod(0o755)
            with patch.object(setup_qemu, 'QEMU_OVERRIDE', binary), patch.dict(os.environ, {'PATH': '/usr/bin:/bin'}):
                args = setup_qemu.qemu_arguments(12340, 23451, 'tcg')
                self.assertEqual(args[0], str(binary))
                self.assertEqual(args[args.index('-L') + 1], str(Path(folder) / 'tools/share/qemu'))

    def test_corrupt_bundled_guest_is_rejected_before_writing_runtime(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            package = root / 'wrapper.zip'
            package.write_bytes(b'corrupt')
            with patch.object(setup_qemu, 'RUNTIME', root / 'runtime'):
                with self.assertRaisesRegex(setup_qemu.SetupError, 'SHA-256'):
                    setup_qemu.install(package)
            self.assertFalse((root / 'runtime/session').exists())


if __name__ == '__main__':
    unittest.main()
