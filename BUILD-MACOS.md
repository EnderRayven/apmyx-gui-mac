# Apple Silicon Mac App

This workspace implements a self-contained arm64 build based on upstream commit
`0303ee01727bb5e499b8a41b3dee996d2aada80c`.
The app includes Python/Qt, the bridge, its Go/Rust/native dependencies,
FFmpeg/FFprobe, QEMU and the SHA-256-pinned Wrapper Lite guest package.
The current local build targets macOS 27 or later because its bundled Homebrew
binaries were built on macOS 27. Earlier macOS releases have not been validated.
Intel and Universal 2 are intentionally outside this build's scope.

## Build

Build-time prerequisites (not required by users of the completed app):

```sh
xcode-select --install
brew install python@3.12 go rust ffmpeg qemu
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-macos-build.lock
python scripts/build_macos.py
```

The backend's separate pinned dependencies are installed under `backend/runtime`.
`gamdl` is built from the vendored source using Rust. Do not merge this runtime
into the GUI environment; its dependency versions intentionally differ.
Go dependencies and backend Python packages are fetched on the build machine.
The Wrapper package is fetched once into `build/vendor`, with its pinned size and
SHA-256 checked before use. A completed app does not fetch this package again.

The build outputs `dist/apmyx.app`. After a backend has already been built,
`python scripts/build_macos.py --skip-backend` rebuilds the GUI/helper and app.
Tool dependencies are copied recursively, their Mach-O load paths are changed
to relative paths, and the full bundle is signed from its nested code outward.
Support data lives in Resources; relative symlinks provide PyInstaller's
`_internal` layout and QEMU's firmware layout without placing unsigned data in
macOS code directories.

## Run and first sign-in

Open `dist/apmyx.app`, or install it by dragging it from the DMG to Applications.
First launch opens a local setup dialog. The included guest is installed in the
user data directory, then booted with the included QEMU. First boot can take
several minutes because the x86_64 guest runs under TCG on Apple Silicon.
Enter your Apple ID, password and verification code in the app's prompts.
The host UI sends input directly to the helper over stdin; these credentials are
not passed as host process command-line arguments or written to app logs.

Use **Settings → Wrapper → Set Up / Sign In** to retry or change the account.
The normal Start/Stop buttons control the installed local instance. The app
automatically starts it on subsequent launches and stops instances it started
when it closes. A Wrapper started outside this app is not stopped by this build.

Writable state stays outside the signed app:

- `~/Library/Application Support/apmyx/config.yaml`
- `~/Library/Application Support/apmyx/update-state.json`
- `~/Library/Application Support/apmyx/wrapper-runtime/wrapper-lite-qemu/`
- `~/Library/Logs/apmyx/apmyx.log`

The guest's `session/data.img` contains account session data. Keep it when
updating the app; do not include it in bug reports or published installers.
An optional `APMYX_DATA_DIR` environment variable redirects state for testing.

## Validation

```sh
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v
python scripts/check_macos_app.py --guest
```

The tests require localhost sockets and process queries. The assembled-app
check restricts PATH to system directories, audits Mach-O dependencies, captures
dynamic library loads, exercises all three bridge status routes, renders the
GUI, installs the included guest without downloading it, boots QEMU, checks the
HTTP status service, and checks credential-prompt cancellation and clean stop.
Results and the GUI screenshot are written under `output/macos-acceptance`.
The guest check also runs the complete first-setup flow in a single helper,
reaches the email prompt and cancels without sending account credentials. This
covers the transition from service boot through clean shutdown to sign-in,
including reaping the helper's QEMU child before testing whether it is alive.
This is isolation on the current Mac, not a separate clean macOS installation.
Actual Apple Music account authentication and real downloads require the user.
The maintainer has since reported successful real downloading; see
`docs/VALIDATION.md` for the scope and remaining acceptance gaps.

## Sign, notarize and package

Without credentials the app is ad-hoc signed for local use. This does not imply
Developer ID trust or Apple notarization.

For a Developer ID build, configure your certificate and a `notarytool` keychain
profile, then run:

```sh
export APMYX_CODESIGN_IDENTITY='Developer ID Application: YOUR NAME (TEAMID)'
export APMYX_NOTARY_PROFILE='apmyx-notary'
python scripts/sign_macos.py dist/apmyx.app
python scripts/package_macos.py
```

The scripts enable Hardened Runtime and timestamps for Developer ID signatures;
QEMU alone receives its JIT entitlement. The packaging script notarizes and
staples the app, creates the DMG, then signs/notarizes/staples the DMG. With no
notary profile it produces local ad-hoc-signed deliverables instead.

Release files:

- `output/releases/apmyx-1.1.1-macos.3-arm64.dmg`
- `output/releases/apmyx-1.1.1-macos.3-arm64.zip`
- `output/releases/apmyx-1.1.1-macos.3-arm64-source.zip`
- `output/releases/SHA256SUMS.txt`

Review `THIRD_PARTY_NOTICES.md` and prepare the corresponding sources and notices
for the exact dependency versions before public redistribution.
The macOS Beta release attaches the DMG and a SHA-256 file. The prior
`v1.1.1-macos.2` release remains a source-only preview. The Beta is ad-hoc signed
and unnotarized; it is not a stable or official upstream Mac distribution.
