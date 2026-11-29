"""Exercise the assembled app using only system PATH and an isolated data folder."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
MAGIC = {b'\xfe\xed\xfa\xce', b'\xce\xfa\xed\xfe', b'\xfe\xed\xfa\xcf', b'\xcf\xfa\xed\xfe',
         b'\xca\xfe\xba\xbe', b'\xbe\xba\xfe\xca', b'\xca\xfe\xba\xbf', b'\xbf\xba\xfe\xca'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--app', type=Path, default=ROOT / 'dist/apmyx.app')
    parser.add_argument('--guest', action='store_true')
    args = parser.parse_args()
    app = args.app.resolve()
    contents = app / 'Contents'
    output = ROOT / 'output/macos-acceptance'
    output.mkdir(parents=True, exist_ok=True)
    data = output / 'isolated-user-data'
    data.mkdir(exist_ok=True)
    env = {**os.environ, 'PATH': '/usr/bin:/bin:/usr/sbin:/sbin',
           'APMYX_DATA_DIR': str(data), 'PYINSTALLER_RESET_ENVIRONMENT': '1'}
    env.pop('PYTHONPATH', None)
    env.pop('VIRTUAL_ENV', None)
    report = {'app': str(app), 'path': env['PATH'],
              'main_sha256': hashlib.sha256((contents / 'MacOS/apmyx').read_bytes()).hexdigest(), 'checks': {}}

    def run(command, *, timeout=120, payload=None, audit=False):
        result = subprocess.run([str(arg) for arg in command], env={**env, **({'DYLD_PRINT_LIBRARIES': '1'} if audit else {})},
                                input=payload, capture_output=True, text=True, timeout=timeout)
        if audit:
            external = [line for line in result.stderr.splitlines() if '/opt/homebrew/' in line or '/usr/local/' in line]
            assert not external, external[:5]
        return result

    run(['codesign', '--verify', '--deep', '--strict', app]).check_returncode()
    report['checks']['signature'] = 'passed (ad-hoc unless Developer ID was supplied)'
    audited = 0
    for path in contents.rglob('*'):
        if not path.is_file() or path.is_symlink():
            continue
        with path.open('rb') as source:
            if source.read(4) not in MAGIC:
                continue
        output_text = subprocess.check_output(['otool', '-L', str(path)], text=True)
        assert '/opt/homebrew/' not in output_text and '/usr/local/' not in output_text, (path, output_text)
        audited += 1
    report['checks']['macho_dependencies'] = f'{audited} Mach-O files; no Homebrew or /usr/local load paths'

    for name in ('qemu-system-x86_64', 'ffmpeg', 'ffprobe'):
        flags = ['--version'] if name.startswith('qemu') else ['-hide_banner', '-version']
        result = run([contents / 'Helpers/tools/bin' / name, *flags], audit=True)
        result.check_returncode()
        report['checks'][name] = result.stdout.splitlines()[0]

    bridge = contents / 'Helpers/bridge/bridge'
    for wrapper, settings in (('applemusicdecrypt', {'applemusicdecrypt-url': 'http://127.0.0.1:1'}),
                              ('legacy', {'decrypt-m3u8-port': '127.0.0.1:1', 'get-m3u8-port': '127.0.0.1:2'}),
                              ('wrapper-v2', {'wrapper-v2-url': 'http://127.0.0.1:1', 'wrapper-v2-decrypt-port': 2})):
        request = {'version': 1, 'request_id': 'bundle-smoke', 'operation': 'status',
                   'wrapper': wrapper, 'settings': {'wrapper': wrapper, **settings}}
        result = run([bridge], payload=json.dumps(request), audit=True)
        events = [json.loads(line) for line in result.stdout.splitlines() if line.startswith('{')]
        assert events and events[-1]['event'] == 'complete', result.stdout + result.stderr[-1500:]
        errors = [event for event in events if event['event'] == 'error']
        assert errors and errors[-1]['code'] == 'wrapper_unavailable', errors
        report['checks']['bridge-' + wrapper] = 'offline error protocol passed; native dependencies loaded'

    # A remote endpoint prevents onboarding or account prompts during this GUI-only check.
    (data / 'config.yaml').write_text('wrapper: applemusicdecrypt\napplemusicdecrypt-url: https://127.0.0.1:1\ncheck-updates: false\n')
    screenshot = output / 'app-window.png'
    with (output / 'gui.log').open('w') as log:
        gui = subprocess.Popen([str(contents / 'MacOS/apmyx'), '-platform', 'offscreen'],
                               env={**env, 'APMYX_SMOKE_SCREENSHOT': str(screenshot)},
                               stdout=log, stderr=subprocess.STDOUT)
        try:
            time.sleep(6)
            assert gui.poll() is None, 'GUI exited; see output/macos-acceptance/gui.log'
            assert screenshot.is_file() and screenshot.stat().st_size > 10000, 'GUI screenshot missing'
        finally:
            gui.terminate()
            gui.wait(timeout=20)
    report['checks']['gui'] = 'started with system PATH; rendered window; writable data outside app'

    if args.guest:
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            port = probe.getsockname()[1]
        runtime = data / 'wrapper-runtime/wrapper-lite-qemu'
        helper = [contents / 'Helpers/wrapper-helper/wrapper-helper', '--runtime-dir', runtime,
                  '--qemu-bin', contents / 'Helpers/tools/bin/qemu-system-x86_64', '--http-port', str(port)]
        result = run([*helper, '--action', 'install', '--package', contents / 'Resources/wrapper/wrapper-lite.zip'])
        (output / 'wrapper-install.log').write_text(result.stdout + result.stderr)
        result.check_returncode()
        try:
            result = run([*helper, '--action', 'start'], timeout=360)
            (output / 'wrapper-start.log').write_text(result.stdout + result.stderr)
            result.check_returncode()
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/status', timeout=10) as response:
                status = json.load(response)
            (output / 'wrapper-status.json').write_text(json.dumps(status, indent=2))
            assert isinstance(status, dict), status
            report['checks']['wrapper_guest'] = 'included package installed offline; QEMU booted; HTTP status answered'
            # Exercise the actual frozen helper sign-in prompt, then cancel before supplying credentials.
            cancelled = run([*helper, '--action', 'login', '--gui'], payload='{"cancel": true}\n', timeout=150)
            assert cancelled.returncode != 0 and '"event": "prompt"' in cancelled.stdout, cancelled.stdout + cancelled.stderr
            report['checks']['gui_login_protocol'] = 'frozen helper emitted credential prompt and handled cancellation'
        finally:
            stopped = run([*helper, '--action', 'stop'], timeout=150)
            (output / 'wrapper-stop.log').write_text(stopped.stdout + stopped.stderr)
            stopped.check_returncode()
        report['checks']['wrapper_stop'] = 'stopped cleanly; session retained'
        # First setup retains its QEMU child in this same helper process, unlike
        # separate start/stop invocations. Reach the login prompt, then cancel.
        first_runtime = data / 'first-setup/wrapper-lite-qemu'
        first = [contents / 'Helpers/wrapper-helper/wrapper-helper', '--runtime-dir', first_runtime,
                 '--qemu-bin', contents / 'Helpers/tools/bin/qemu-system-x86_64', '--http-port', str(port),
                 '--action', 'setup', '--package', contents / 'Resources/wrapper/wrapper-lite.zip', '--gui']
        result = run(first, payload='{"cancel": true}\n', timeout=360)
        (output / 'wrapper-first-setup.log').write_text(result.stdout + result.stderr)
        assert result.returncode != 0 and '"kind": "email"' in result.stdout, result.stdout + result.stderr
        assert 'did not shut down cleanly' not in result.stderr, result.stderr
        assert not (first_runtime / 'process.json').exists(), 'First setup left a guest process record'
        report['checks']['wrapper_first_setup'] = 'single helper installed and booted guest, reaped clean shutdown, reached email prompt; cancellation passed'
    report['limitations'] = ['Apple Music account login and real downloads require user acceptance.',
                             'Notarization requires a Developer ID certificate.',
                             'PATH and load paths are isolated; this is not a separate clean macOS machine.']
    (output / 'report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
