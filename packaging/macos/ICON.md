# macOS icon

`src/assets/apmyx-macos-rounded.png` is the macOS-only icon source.
The original coral emblem, white italic `apmyx` wordmark and dark background
are retained. The outer shape is a rounded square with a transparent margin.
Other platforms continue to use the upstream `src/assets/icon.ico`.
The build converts the macOS source into `packaging/macos/apmyx.icns` and also
uses the same PNG for the running Qt application's icon.

Created using the built-in imagegen tool, with `src/assets/icon.ico` converted
to PNG as its reference. Final prompt:

> Shape-only edit: preserve the original coral emblem, exact white italic apmyx
> wordmark, centered composition, dark background and original palette. Only
> change the sharp square into a macOS rounded square with smooth corners and
> true transparent exterior. Do not remove text, redesign the logo or recolor.
