"""Create the drag-to-Applications DMG and ZIP, then optional Developer ID notarization."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    subprocess.run([str(arg) for arg in args], check=True)


def main():
    app = ROOT / 'dist/apmyx.app'
    output = ROOT / 'output/releases'
    output.mkdir(parents=True, exist_ok=True)
    stage = ROOT / 'build/dmg-stage'
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir()
    profile = os.environ.get('APMYX_NOTARY_PROFILE')
    if profile:
        if not os.environ.get('APMYX_CODESIGN_IDENTITY'):
            raise SystemExit('Developer ID signing is required before notarization.')
        upload = ROOT / 'build/apmyx-notarization.zip'
        run('ditto', '-c', '-k', '--keepParent', app, upload)
        run('xcrun', 'notarytool', 'submit', upload, '--keychain-profile', profile, '--wait')
        run('xcrun', 'stapler', 'staple', app)
        run('xcrun', 'stapler', 'validate', app)
    shutil.copytree(app, stage / 'apmyx.app', symlinks=True)
    (stage / 'Applications').symlink_to('/Applications', target_is_directory=True)
    (stage / '使用说明.txt').write_text(
        '将 apmyx.app 拖入 Applications 后启动。\n'
        '仅支持 Apple Silicon，当前构建最低 macOS 27。\n'
        '本地 Wrapper、QEMU、FFmpeg 和全部 Python 运行依赖均已包含。\n'
        '首次启动按窗口提示登录 Apple Music；也可在 Settings → Wrapper → Set Up / Sign In 重新登录。\n'
        '配置与会话位于 ~/Library/Application Support/apmyx，更新应用时请保留。\n'
        + ('本版本已完成 Apple 公证。\n' if profile else
           '本版本为本机临时签名，尚未完成 Developer ID 签名及 Apple 公证。\n'))
    stem = 'apmyx-1.1.1-macos.3-arm64'
    dmg = output / (stem + '.dmg')
    archive = output / (stem + '.zip')
    run('hdiutil', 'create', '-ov', '-volname', 'apmyx', '-srcfolder', stage, '-format', 'UDZO', dmg)
    if profile:
        run('codesign', '--force', '--sign', os.environ['APMYX_CODESIGN_IDENTITY'], '--timestamp', dmg)
        run('xcrun', 'notarytool', 'submit', dmg, '--keychain-profile', profile, '--wait')
        run('xcrun', 'stapler', 'staple', dmg)
        run('xcrun', 'stapler', 'validate', dmg)
    archive.unlink(missing_ok=True)
    run('ditto', '-c', '-k', '--keepParent', app, archive)
    source_archive = output / (stem + '-source.zip')
    excluded = {'__pycache__', '.git', '.venv', 'target', 'runtime', 'wrapper-runtime', 'bin'}
    source_paths = []
    for name in ('src', 'backend', 'scripts', 'packaging', 'tests', 'docs', '.github'):
        source_paths.extend(path for path in (ROOT / name).rglob('*')
                            if path.is_file() and not excluded.intersection(path.relative_to(ROOT).parts)
                            and path.suffix not in ('.pyc', '.log'))
    source_paths.extend(path for path in ROOT.iterdir() if path.is_file() and
                        path.suffix in ('.md', '.txt', '.lock', '.sh', '.cmd') or path.name in ('LICENSE', '.gitignore'))
    with zipfile.ZipFile(source_archive, 'w', compression=zipfile.ZIP_DEFLATED) as package:
        for path in sorted(source_paths):
            package.write(path, 'apmyx-gui-mac/' + path.relative_to(ROOT).as_posix())
    lines = []
    for path in (dmg, archive, source_archive):
        digest = hashlib.sha256()
        with path.open('rb') as source:
            for block in iter(lambda: source.read(1024 * 1024), b''):
                digest.update(block)
        lines.append(f'{digest.hexdigest()}  {path.name}')
        print(f'{path}: {path.stat().st_size / 1024**2:.1f} MiB')
    (output / 'SHA256SUMS.txt').write_text('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
