"""Sign nested Mach-O code first, then bundles. Defaults to local ad-hoc signing."""
import os
from pathlib import Path
import subprocess
import sys

MAGIC = {b'\xfe\xed\xfa\xce', b'\xce\xfa\xed\xfe', b'\xfe\xed\xfa\xcf', b'\xcf\xfa\xed\xfe',
         b'\xca\xfe\xba\xbe', b'\xbe\xba\xfe\xca', b'\xca\xfe\xba\xbf', b'\xbf\xba\xfe\xca'}


def sign(app):
    identity = os.environ.get('APMYX_CODESIGN_IDENTITY', '-')
    options = ['codesign', '--force', '--sign', identity]
    if identity != '-':
        options += ['--options', 'runtime', '--timestamp']
    paths = []
    for path in app.rglob('*'):
        if path.is_file() and not path.is_symlink():
            with path.open('rb') as source:
                if source.read(4) in MAGIC:
                    paths.append(path)
    for path in sorted(paths, key=lambda p: len(p.parts), reverse=True):
        if path.parent == app / 'Contents/MacOS':
            continue  # Signing the main executable signs its outer bundle as well.
        extra = []
        if path.name == 'qemu-system-x86_64':
            extra = ['--entitlements', str(Path(__file__).resolve().parents[1] / 'packaging/macos/qemu-entitlements.plist')]
        subprocess.run(options + extra + [str(path)], check=True)
    for path in sorted(app.rglob('*.framework'), key=lambda p: len(p.parts), reverse=True):
        subprocess.run(options + [str(path)], check=True, capture_output=True)
    subprocess.run(options + [str(app)], check=True)
    subprocess.run(['codesign', '--verify', '--deep', '--strict', '--verbose=2', str(app)], check=True)
    print(f'Signed {len(paths)} Mach-O files. Identity: {identity}')


if __name__ == '__main__':
    sign(Path(sys.argv[1]).resolve())
