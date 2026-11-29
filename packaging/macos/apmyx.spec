from pathlib import Path

root = Path(SPECPATH).resolve().parents[1]
a = Analysis(
    [str(root / 'src/main.py')],
    pathex=[str(root), str(root / 'src')],
    datas=[(str(root / 'src/assets'), 'src/assets')],
    hiddenimports=['PyQt6.QtMultimedia', 'PyQt6.QtMultimediaWidgets', 'PyQt6.QtSvg'],
    excludes=['tkinter', 'pytest', 'unittest'],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='apmyx',
          console=False, argv_emulation=False, target_arch='arm64',
          codesign_identity=None, entitlements_file=None)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='apmyx')
app = BUNDLE(coll, name='apmyx.app', icon=str(root / 'packaging/macos/apmyx.icns'),
             bundle_identifier='io.github.rwnk12.apmyx.mac',
             info_plist={
                 'CFBundleShortVersionString': '1.1.1',
                 'CFBundleVersion': '1.1.1.2',
                 'LSMinimumSystemVersion': '27.0',
                 'NSHighResolutionCapable': True,
                 'NSPrincipalClass': 'NSApplication',
                 'NSHumanReadableCopyright': 'apmyx contributors · GPL-3.0',
             })
