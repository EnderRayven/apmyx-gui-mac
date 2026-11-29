# Changelog

## v1.1.1-macos.2 — 2026-11-29 — Source preview

Unofficial Apple Silicon adaptation based on upstream
`rwnk-12/apmyx-gui@0303ee01727bb5e499b8a41b3dee996d2aada80c`.

### Added

- arm64 PyInstaller App Bundle and standalone Wrapper helper builds.
- Bundled QEMU, FFmpeg/FFprobe and relative native library dependency closure.
- In-app local Wrapper setup, credential prompts over stdin and cancellation.
- Per-user configuration, update state, logs and persistent guest session paths.
- Ad-hoc signing and optional Developer ID signing/notarization packaging scripts.
- Rounded macOS icon preserving the upstream wordmark and palette.
- Assembled-app checks for isolated PATH, native dependencies and real guest boot.

### Fixed

- Reap QEMU children before treating a clean shutdown as still running.
- Allow reuse of a recently closed HTTP port while rejecting active listeners.
- Preserve an active login helper during app shutdown until cleanup finishes.
- Keep writable state outside the signed app and preserve it across updates.
- Select macOS arm64 update assets and use this fork's release endpoint.

### Validation and distribution scope

- 213 local tests passed; installed-app first setup, start/stop and cancellation passed.
- Maintainer-reported real downloading works; the full format matrix is unverified.
- Source-only prerelease. No App, DMG, guest image or account/session data is attached.
- Current local App target is Apple Silicon and macOS 27+; Intel is outside scope.
- Binary redistribution review, clean-machine acceptance and notarization remain outstanding.
