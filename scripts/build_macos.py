"""Reproducible arm64 app assembly. Run in the GUI build virtualenv."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import sysconfig

ROOT = Path(__file__).resolve().parents[1]


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, cwd=ROOT, **kwargs)


def download_wrapper():
    sys.path.insert(0, str(ROOT / 'scripts/wrappers'))
    import setup_qemu
    package = setup_qemu.source()[1]
    destination = ROOT / 'build/vendor/wrapper-lite.zip'
    destination.parent.mkdir(parents=True, exist_ok=True)
    setup_qemu.download(package['url'], destination, package['sha256'], package['size'])
    return destination


def copy_package_licenses(destination):
    for label, folder in (('gui', Path(sysconfig.get_path('purelib'))), ('backend', ROOT / 'backend/runtime')):
        for metadata in folder.glob('*.dist-info'):
            for source in metadata.rglob('*'):
                if source.is_file() and any(word in source.name.lower() for word in ('license', 'copying', 'notice')):
                    target = destination / 'python' / label / metadata.name / source.relative_to(metadata)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, target)
    python_license = Path(sysconfig.get_path('stdlib')) / 'LICENSE.txt'
    if python_license.is_file():
        shutil.copy2(python_license, destination / 'Python-LICENSE.txt')


def main():
    os.environ['PYINSTALLER_CONFIG_DIR'] = str(ROOT / 'build/pyinstaller-cache')
    parser = argparse.ArgumentParser()
    parser.add_argument('--skip-backend', action='store_true')
    parser.add_argument('--download-only', action='store_true')
    args = parser.parse_args()
    if platform.system() != 'Darwin' or platform.machine() != 'arm64':
        raise SystemExit('Build on Apple Silicon macOS with an arm64 Python.')
    package = download_wrapper()
    if args.download_only:
        return
    if not args.skip_backend:
        run(sys.executable, 'scripts/build_backends.py', '--bundle')
    from PIL import Image
    Image.open(ROOT / 'src/assets/apmyx-macos-rounded.png').convert('RGBA').save(ROOT / 'packaging/macos/apmyx.icns', format='ICNS')
    run(sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onedir',
        '--name', 'wrapper-helper', '--target-arch', 'arm64',
        '--distpath', ROOT / 'build/helpers', '--workpath', ROOT / 'build/helper-work',
        '--specpath', ROOT / 'build', '--add-data',
        str(ROOT / 'scripts/wrappers/qemu') + ':qemu', ROOT / 'scripts/wrappers/setup_qemu.py')
    run(sys.executable, '-m', 'PyInstaller', '--clean', '--noconfirm', 'packaging/macos/apmyx.spec')
    app = ROOT / 'dist/apmyx.app'
    helpers = app / 'Contents/Helpers'
    helpers.mkdir(exist_ok=True)
    for source, name in ((ROOT / 'backend/bin/bridge', 'bridge'),
                         (ROOT / 'build/helpers/wrapper-helper', 'wrapper-helper')):
        shutil.copytree(source, helpers / name, symlinks=True)
        support = app / 'Contents/Resources/runtimes' / name
        support.parent.mkdir(exist_ok=True)
        shutil.move(str(helpers / name / '_internal'), str(support))
        (helpers / name / '_internal').symlink_to('../../Resources/runtimes/' + name, target_is_directory=True)
    run(sys.executable, 'scripts/bundle_macos_tools.py', helpers / 'tools')
    resources = app / 'Contents/Resources'
    (resources / 'wrapper').mkdir(exist_ok=True)
    shutil.copy2(package, resources / 'wrapper/wrapper-lite.zip')
    shutil.copy2(ROOT / 'scripts/wrappers/qemu/source.json', resources / 'wrapper/source.json')
    notices = resources / 'licenses'
    notices.mkdir(exist_ok=True)
    copy_package_licenses(notices)
    shutil.move(str(helpers / 'tools/licenses'), str(notices / 'tools'))
    shutil.move(str(helpers / 'tools/manifest.json'), str(resources / 'tools-manifest.json'))
    (resources / 'tools').mkdir(exist_ok=True)
    shutil.move(str(helpers / 'tools/share'), str(resources / 'tools/share'))
    (helpers / 'tools/share').symlink_to('../../Resources/tools/share', target_is_directory=True)
    shutil.copy2(ROOT / 'LICENSE', notices / 'apmyx-GPL-3.0.txt')
    shutil.copy2(ROOT / 'THIRD_PARTY_NOTICES.md', notices / 'THIRD_PARTY_NOTICES.md')
    for source, name in ((ROOT / 'backend/providers/applemusicdecrypt/LICENSE.txt', 'AppleMusicDecrypt-LICENSE.txt'),
                         (ROOT / 'backend/providers/gamdl/LICENSE', 'GAMDL-LICENSE'),
                         (ROOT / 'src/assets/Inter/Inter_Tight/OFL.txt', 'Inter-OFL.txt')):
        if source.exists():
            shutil.copy2(source, notices / name)
    try:
        source_commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        source_commit = None
    manifest = {'version': '1.1.1-macos.3', 'source_commit': source_commit,
                'upstream_commit': '0303ee01727bb5e499b8a41b3dee996d2aada80c',
                'architecture': 'arm64', 'python': sys.version,
                'build_macos': platform.mac_ver()[0],
                'wrapper_sha256': hashlib.sha256(package.read_bytes()).hexdigest()}
    (resources / 'build-manifest.json').write_text(json.dumps(manifest, indent=2))
    run(sys.executable, 'scripts/sign_macos.py', app)
    print(f'Built {app}')


if __name__ == '__main__':
    main()
