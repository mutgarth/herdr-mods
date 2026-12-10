# Validation — 2026-12-10

Tested locally on Apple Silicon macOS with Herdr Desktop 0.1.20, mpv 0.42.0
(Homebrew 0.42.0_1), and FFmpeg 9.1. No private recordings or screenshots are
included in the repository.

## Passed

- 8 Python tests: subprocess arguments preserve filenames as data; video/audio
  routing; local versus remote spaces; bounded text/binary previews; Unicode
  truncation; rejected missing files, directories, URLs and control characters.
- 3 JavaScript tests: local link paths, remote/unresolved path refusal, manifest
  coverage and extension boundaries.
- `herdr-app check` passes for the installed mod; live `status` reports no errors.
- An existing local Vedit export displayed inside a Herdr terminal player tab.
  The generated test video also displayed through Kitty graphics.
- Native background player acceptance used generated MP4/GIF/WAV fixtures and
  mpv's local IPC: playback advanced, pause worked, and seeking reached 1 second.
  MP4 starts paused; GIF and audio start playing. Tests were muted and their
  temporary tabs were closed afterward.
- A generated two-page PDF rendered in the native preview. Clicking Next changed
  both the page counter and displayed content from page ONE to page TWO.
- PNG conversion and PDF pages 1/2 produced valid raster previews. The review
  caught and fixed Herdr's requirement for app-home-relative image asset paths.
- The `media-viewer` link handler is registered in a personal copy of the main
  layout. The shipped main layout is unchanged. No app restart was required.
- Homebrew linkage checks for mpv, FFmpeg and SDL3 passed. Python SSL and SQLite
  imports passed after dependency installation.

## Limits and follow-up

- Actual terminal Cmd-click dispatch, drag/drop and the native file-picker
  selection flow have not received a complete UI acceptance run. Link policy,
  manifest validation, registration, direct launch and PDF navigation were tested.
- Video resize uses terminal dimensions at launch; reopen after resizing. If the
  terminal omits pixel sizes, font metrics are estimated. Performance and audio
  quality have not been benchmarked across large/high-frame-rate recordings.
- One audio underrun was observed while building the PDF helper during initial
  playback. The launcher now requests a 0.5-second audio buffer; the muted native
  acceptance checks passed, but they do not establish audible quality or A/V sync.
- PDF password entry, text search/selection and links are not implemented. PDF
  pages are rendered images. SVG previews currently use a 4:3 logical viewport.
- HEIC/AVIF/WebP/TIFF and every listed codec were not individually tested. Decoder
  availability depends on macOS and mpv; errors are displayed in the mod.
- Generated image/PDF caches have no eviction policy. Clear
  `~/.config/herdr-app/media-viewer-cache/` manually when needed.
- macOS only; no Linux/Windows acceptance. Python/Swift helpers are local tools,
  not browser code, and do not upload media.

## Normal-click workaround

The focused Codex conversation handles labeled file links internally. Its hidden
target is not necessarily an OSC 8 hyperlink, so the terminal handler cannot
reliably receive Command-click on that label. The original Command-click guidance
was insufficient for this case. No Codex configuration or binary was changed.

A native media shelf now opens with **Media: show beside chat**. File cards use
ordinary GPUI click callbacks to launch the existing player/preview route. The
current local video was registered with the label **Native test video** and the
shelf was opened beside the conversation. A player tab appeared after registration
and interaction with the shelf; a complete assistant-controlled click acceptance
was not performed while the user was actively switching workspaces.

Two additional Python tests cover saved-file ordering, deduplication, retained
labels, removed files, the 20-item limit, and registration without starting a
player. The total is now 10 Python tests plus 3 JavaScript tests. Herdr's mod check
passes. The shelf watches only its own small state folder, with no polling of
terminal content or recording folders.

## QuickTime video handoff

At the user's request, normal video opening now calls
`/usr/bin/open -a "QuickTime Player" <file>` directly. It creates no terminal
player and requires no changes to Codex. Video cards explicitly say **Open in
QuickTime**. A dedicated **Media** tab was created in the local Vedit space.

A new routing test verifies the exact argument array (including a filename with
spaces and shell punctuation) and ensures no Herdr player tab is created. Totals:
11 Python tests and 3 JavaScript tests, all passing; installed mod check passes.
The actual local MP4 was opened and its picture verified in QuickTime during the
session. Assistant-controlled card clicking remained interrupted by concurrent UI
changes, so that precise interaction is not claimed as a passed acceptance check.

Earlier terminal-video checks above describe the optional `play` route, not the
current default. Video formats unsupported by QuickTime still need another player.

## Environment changes

Installing mpv through Homebrew pulled in new dependencies and upgraded existing
ones, including FFmpeg and the Homebrew `python3` symlink (Python 3.15.3). An
attempt to interrupt the unexpectedly broad upgrade was not immediate; Homebrew
completed the dependency installation. Linkage checks passed afterward. Other
projects' full test suites were not run. The mod explicitly uses `/usr/bin/python3`
and does not depend on the new Homebrew Python.

The local setup created a personal `media-workspace` layout from `main` to enable
the new file-link handler. No shipped mod, agent terminal or Vedit source was
changed. Only this mod's test/player tabs were created by the implementation.
