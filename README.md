# Herdr mods

Personal, local-first mods for [Herdr Desktop](https://github.com/herdrdev/herdr-app).
Each mod lives in its own folder under `mods/`. This repository is independent of
Herdr and does not alter its shipped mods.

## Media viewer

Open videos in **QuickTime Player from a normal-click Herdr card**, preview
PDFs/images/text in native mod panes, and play audio/GIFs in a Herdr terminal.

Supported routes:

| Files | Viewer |
| --- | --- |
| Video files, including MP4 and MOV | QuickTime Player (format/codec support varies) |
| GIF | Animated mpv playback |
| MP3, M4A, AAC, WAV, FLAC, OGG, Opus, AIFF | mpv audio playback |
| PNG, JPEG, WebP, AVIF, HEIC, TIFF, BMP, SVG | Native image preview; fit and zoom |
| PDF | Native PDFKit page rasterization; page navigation and zoom |
| UTF-8 text, Markdown, JSON, code | Read-only text editor; preview capped at 400 KB |

Video codec support depends on QuickTime; audio/GIF support depends on mpv.
Image formats depend on macOS's decoders. Press **Space** in QuickTime to play
or pause. MP4 playback has been verified with a local export; not every video
container is supported by QuickTime.

### Install on macOS

Requirements: Herdr Desktop with file-link handlers, Python 3, Xcode Command Line
Tools (`swiftc` for the small PDFKit helper), and mpv with Kitty output.

```sh
brew install mpv
git clone https://github.com/mutgarth/herdr-mods.git
cd herdr-mods
/usr/bin/python3 scripts/install.py
```

Homebrew may upgrade existing dependencies when installing mpv. The installer
itself installs `~/.config/herdr-app/mods/media-viewer/`; it does not install
dependencies or edit settings, keybindings, or shipped mods. Run with `--replace`
to update a previously reviewed installation. No restart is required.

### Open a file now

```sh
/usr/bin/python3 bin/herdr-media /absolute/path/to/video.mp4
```

Or open Herdr's command palette and choose **Media viewer: open a file**, then
use **Open file…** or drop a file on the viewer. For normal clicks beside a Codex
conversation, choose **Media: show beside chat**. This opens a native media shelf;
click any saved file card to open it, without a modifier key.

Opened files are remembered automatically. Agents can register a new export
without opening a player or changing focus:

```sh
/usr/bin/python3 bin/herdr-media add /absolute/path/to/export.mp4 --label "Latest export"
```

The shelf updates when an export is registered. It keeps the latest 20 local
files, removes duplicates, preserves custom labels and hides missing files. It
does not search your home folder or watch raw recordings. History stays in
`~/.config/herdr-app/media-viewer-state/`.

When an actual file path is exposed in terminal output, Herdr supports Cmd-click
(Ctrl-click on other platforms). Herdr activates
link handlers automatically for personal layouts; if yours does not, add
`"media-viewer"` to your personal layout's `link_handlers` list. Do not edit a
shipped layout; duplicate it first.

**Inside Codex CLI:** a focused conversation's labeled file link is handled by
Codex's built-in preview. It may not expose a terminal hyperlink for Herdr to
follow, including with Command held. Use the native media shelf for dependable
normal clicks. The mod does not change Codex's click handling or require a custom
Codex build. A `result.mp4` tab inside Codex is not a Herdr player.

Videos open directly in QuickTime without creating an mpv terminal. The Media
shelf labels their cards **Open in QuickTime**. Codex's conversation link still
uses Codex's own preview; use the separate Herdr shelf or the CLI command above.

Terminal audio/GIF player controls: **Space** play/pause, **←/→** seek 5 seconds, **↑/↓** seek 60
seconds, **M** mute, **9/0** volume, **Q** close the player tab. At end of a video,
the last frame remains visible. **Home** seeks to the beginning.

The optional `helper.py play <file>` command retains experimental terminal video
playback when explicitly run in a Herdr terminal. Normal video cards use QuickTime.
Terminal graphics hosts that omit pixel
dimensions use a font-size estimate at launch. If the image is too large or small,
set `HERDR_MEDIA_CELL_WIDTH` and `HERDR_MEDIA_CELL_HEIGHT` in the environment of
the player (defaults on macOS: 17 × 34 physical pixels). Reopen after resizing a
pane; responsive video resizing is not implemented yet.

### Privacy and boundaries

Media stays on the computer. The mod does not upload files or fetch URLs. Remote
terminal paths and unresolved paths pass to other handlers; they are never opened
as a same-named local file. Helpers use argument arrays, not a shell. Generated
PDF/image previews are cached under `~/.config/herdr-app/media-viewer-cache/`
because Herdr's native image loader requires assets relative to its app home.
Delete that directory to clear previews. Cache eviction is currently manual.

Herdr mods are trusted local code. Review before installing. Arbitrary binary
formats have a details view and an explicit **Open externally** action rather
than an invented inline renderer. This version targets macOS; Linux/Windows have
not been validated.

### Development and checks

```sh
/usr/bin/python3 -m unittest discover -s tests -v
node --test tests/*.test.mjs
herdr-app check ~/.config/herdr-app/mods/media-viewer
herdr-app status
```

Read Herdr's generated `AGENTS.md`, `herdr.d.ts` and `gpui-kit.d.ts` in its app
home. Add future mods under `mods/<name>/` and keep private media out of Git.
See [validation](docs/validation.md) for the tested version and limitations.

### Uninstall

Close this mod's preview/player tabs, then remove only
`~/.config/herdr-app/mods/media-viewer/`. Remove its entry from a personal layout's
`link_handlers` list if present. Your terminals and other mods remain independent.
