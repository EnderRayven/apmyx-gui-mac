# macOS Beta validation

## Tested environment

- macOS 27.0.1, Apple Silicon arm64.
- Python 3.12.15, Go 1.27.1, Cargo/Rust 1.99.1.
- QEMU 11.1.3, FFmpeg/FFprobe 9.0.2.
- Upstream base: `0303ee01727bb5e499b8a41b3dee996d2aada80c`.

Source CI runs on a macOS 15 arm64 runner. It checks source and bridge behavior,
not compatibility of the App assembled with macOS 27 Homebrew binaries on macOS 15.

## Completed locally

- 213 automated tests, including real subprocess reaping and TCP port reuse.
- Ad-hoc signature integrity for the assembled app and nested code.
- 359 Mach-O files audited for external Homebrew or `/usr/local` load paths.
- Tools and all three bridge status adapters exercised with system-only PATH.
- GUI launch and rendering with an isolated data directory.
- Included Wrapper package size/hash validation and offline installation.
- Actual QEMU guest boot, HTTP response, saved session and clean stop.
- First setup in one helper: install, service boot, shutdown/reaping, reach the
  email prompt and cancel before supplying credentials.
- ZIP integrity, SHA-256 and read-only mounted DMG signature validation.
- The installed app was replaced and tested at `/Applications/apmyx.app`.
- The maintainer confirmed real downloading works. The specific codecs and
  advanced features covered by that manual check were not recorded.

## Not claimed

- Complete ALAC/AAC/Atmos/MV and batch-download acceptance matrix.
- Real-account authentication automated by CI or supplied credentials in tests.
- Another clean Mac, default Gatekeeper settings, or older macOS releases.
- Developer ID signing, notarization or App Store review.
- Complete Legacy/Wrapper v2 dependency bundling or end-to-end acceptance.
- Approval to redistribute every binary downloaded by the optional local build.

The Beta release includes a prebuilt DMG in addition to tagged source and build
scripts. No personal logs, account configuration or authenticated session disk
is included. Generated apps and guest packages remain excluded from Git history;
the runtime's initial guest resources are inside the DMG only.
