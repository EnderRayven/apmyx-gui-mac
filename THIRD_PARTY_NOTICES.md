# apmyx for Apple Silicon

This local arm64 build is based on rwnk-12/apmyx-gui commit
0303ee01727bb5e499b8a41b3dee996d2aada80c (GPL-3.0).
Upstream source: https://github.com/rwnk-12/apmyx-gui
The modified application source and build scripts are published in this fork.
The macOS Beta DMG includes the runtime components described below. The exact
application sources are available at the matching release tag; native dependency
versions, original hashes, available notices and Homebrew build recipes accompany
the app under Contents/Resources. No personal configuration or authenticated
guest session disk is included. The guest package contains its upstream initial
disk image, which is copied to a private user directory on first setup.

Included components retain their respective licenses:

- PyQt6: https://www.riverbankcomputing.com/software/pyqt/
- Qt: https://www.qt.io/licensing/
- Python: https://www.python.org/psf/license/
- PyInstaller: https://pyinstaller.org/
- QEMU (GPL-2.0 and component licenses): https://www.qemu.org/download/
- FFmpeg (this Homebrew configuration includes GPL components): https://ffmpeg.org/download.html
- Wrapper Lite guest package, pinned source and hashes: https://github.com/rwnk-12/apmyx-setup-lite
- AppleMusicDecrypt: https://github.com/WorldObservationLog/AppleMusicDecrypt
- GAMDL: https://github.com/glomatico/gamdl
- Temari: https://pypi.org/project/temari/
- Inter font: SIL Open Font License, included as Inter-OFL.txt.

Tool dependency versions and original SHA-256 values are recorded under
Contents/Resources/tools-manifest.json. Available Homebrew license files and
formula source metadata are included under Contents/Resources/licenses/tools.
Available license files from installed Python packages are included under
Contents/Resources/licenses/python.

Before public redistribution, prepare corresponding sources and required notices
for the exact bundled versions and any local changes.
