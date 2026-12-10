#!/usr/bin/python3
"""Local media routing for Herdr. No network, shell interpolation or uploads."""
import argparse
import codecs
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import termios
import tempfile
import time

ROOT = Path(__file__).resolve().parent
VIDEO = {"mp4", "m4v", "mov", "webm", "mkv", "avi", "mpeg", "mpg"}
AUDIO = {"mp3", "m4a", "aac", "wav", "flac", "ogg", "opus", "aiff"}
IMAGES = {"png", "jpg", "jpeg", "webp", "avif", "heic", "heif", "tif", "tiff", "bmp", "svg"}
TEXT_LIMIT = 400_000


def state_folder():
    folder = Path(os.environ.get("HERDR_APP_HOME", str(Path.home() / ".config/herdr-app"))) / "media-viewer-state"
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    return folder


def recent_items():
    file = state_folder() / "recent.json"
    if not file.exists():
        return []
    if file.stat().st_size > 1024 * 1024:
        raise ValueError("Media history is too large")
    rows = json.loads(file.read_text())
    if not isinstance(rows, list):
        raise ValueError("Invalid media history")
    return [r for r in rows if isinstance(r, dict) and isinstance(r.get("file"), str)
            and isinstance(r.get("name"), str) and Path(r["file"]).is_file()][:20]


def remember(path, label=None):
    path = local_file(str(path))
    folder = state_folder()
    with (folder / "recent.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        rows = recent_items()
        previous = next((r["name"] for r in rows if r["file"] == str(path)), path.name)
        rows = [r for r in rows if r["file"] != str(path)]
        item = {"file": str(path), "name": (label or previous)[:180], "kind": kind(path), "added": time.time()}
        rows.insert(0, item)
        with tempfile.NamedTemporaryFile(mode="w", dir=folder, delete=False) as pending:
            json.dump(rows[:20], pending)
        os.replace(pending.name, folder / "recent.json")
    return item


def local_file(value):
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError("File paths containing control characters are not supported")
    if "://" in value:
        raise ValueError("Only local file paths are supported")
    path = Path(value).expanduser().resolve(strict=True)
    if not path.is_file():
        raise ValueError("Choose a regular file")
    return path


def kind(path):
    ext = path.suffix.lower().lstrip(".")
    if ext in VIDEO:
        return "video"
    if ext in AUDIO:
        return "audio"
    if ext == "gif":
        return "animation"
    if ext in IMAGES:
        return "image"
    if ext == "pdf":
        return "pdf"
    return "file"


def executable(name):
    options = [shutil.which(name), str(Path.home() / ".local/bin" / name)]
    if name == "herdr-app":
        options.append(str(Path.home() / "Applications/Herdr.app/Contents/MacOS/Herdr"))
    options.extend(["/opt/homebrew/bin/" + name, "/usr/local/bin/" + name])
    for candidate in options:
        if candidate and Path(candidate).is_file() and os.access(candidate, os.X_OK):
            return candidate
    raise ValueError("Missing " + name + (". Install it with: brew install mpv" if name == "mpv" else ""))


def call(args, timeout=30):
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        raise ValueError(r.stderr.strip() or r.stdout.strip() or "Command failed")
    return r.stdout


def app_command(command, args):
    output = call([executable("herdr-app"), "do", command, json.dumps(args)])
    result = json.loads(output)
    if result.get("error"):
        raise ValueError(result["error"])
    return result


def local_space():
    state = json.loads(call([executable("herdr-app"), "ls"]))
    spaces = [s for s in state.get("spaces", []) if s.get("machine") is None]
    if not spaces:
        raise ValueError("Open a local Herdr space before opening local media")
    return next((s["id"] for s in spaces if s.get("active")), spaces[0]["id"])


def open_file(path, space=None):
    if space and "/" in space:
        raise ValueError("Local media must be opened in a local Herdr space")
    if kind(path) == "video":
        call(["/usr/bin/open", "-a", "QuickTime Player", path])
        return {"viewer": "QuickTime Player", "file": str(path)}
    args = {"name": "Media · " + path.name}
    args["space"] = space or local_space()
    if kind(path) in {"audio", "animation"}:
        executable("mpv")  # Fail before creating a tab if the dependency is missing.
        args["argv"] = ["/usr/bin/python3", str(ROOT / "helper.py"), "play", str(path)]
    else:
        args.update({"mod": "media-viewer", "props": {"file": str(path)}})
    return app_command("tab.new", args)


def player_args(path, width=1280, height=720):
    args = [executable("mpv"), "--no-config", "--load-scripts=no", "--ytdl=no", "--access-references=no",
            "--input-conf=" + str(ROOT / "input.conf"), "--input-default-bindings=no",
            "--profile=sw-fast", "--keep-open=always", "--volume=50", "--audio-buffer=0.5",
            "--term-status-msg=Space: play/pause | arrows: seek | m: mute | q: close | ${time-pos} / ${duration}"]
    if kind(path) == "audio":
        args.extend(["--vo=null", "--vid=no", "--force-window=no"])
    else:
        args.extend(["--vo=kitty", "--vo-kitty-use-shm=no", "--osd-level=0",
                     "--vo-kitty-width=" + str(width), "--vo-kitty-height=" + str(height)])
        if kind(path) == "animation":
            args.append("--loop-file=inf")
        else:
            args.append("--pause")
    return args + ["--", str(path)]


def terminal_pixels():
    try:
        rows, cols, width, height = struct.unpack("HHHH", fcntl.ioctl(sys.stdout.fileno(), termios.TIOCGWINSZ, b"\0" * 8))
        # Some terminal hosts omit pixel dimensions. Estimate at Retina scale;
        # explicit environment overrides allow other fonts/displays to fit.
        cell_w = int(os.environ.get("HERDR_MEDIA_CELL_WIDTH", "17" if sys.platform == "darwin" else "9"))
        cell_h = int(os.environ.get("HERDR_MEDIA_CELL_HEIGHT", "34" if sys.platform == "darwin" else "18"))
        return max(160, width or cols * cell_w), max(120, (height - cell_h * 3) if height else (rows - 3) * cell_h)
    except (OSError, ValueError):
        return 1280, 720


def play(path):
    args = player_args(path, *terminal_pixels())
    if kind(path) != "audio" and "kitty" not in call([args[0], "--no-config", "--vo=help"]):
        raise ValueError("This mpv build lacks Kitty output. Install a recent mpv build.")
    # Replace this launcher, so Q/closing the tab stops its actual player.
    os.execv(args[0], args)


def cached_image(path, page):
    # GPUI resolves image assets against app home, including absolute-looking
    # strings. Keep previews in an app-owned cache and return relative asset IDs.
    app_home = Path(os.environ.get("HERDR_APP_HOME", str(Path.home() / ".config/herdr-app")))
    cache = app_home / "media-viewer-cache"
    cache.mkdir(parents=True, exist_ok=True, mode=0o700)
    stat = path.stat()
    key = hashlib.sha256((str(path) + str(stat.st_mtime_ns) + str(stat.st_size) + str(page)).encode()).hexdigest()
    output = cache / (key + ".png")
    if path.suffix.lower() == ".pdf":
        renderer = ROOT / "pdf-render"
        if not renderer.is_file():
            raise ValueError("PDF helper missing. Run scripts/install.py again (requires Xcode Command Line Tools).")
        result = json.loads(call([renderer, path, page, output]))
        result["image"] = "media-viewer-cache/" + output.name
        return result
    if path.suffix.lower() == ".svg":
        output = output.with_suffix(".svg")
        if path.stat().st_size > 16 * 1024 * 1024:
            raise ValueError("SVG exceeds Herdr's 16 MB image asset limit")
        if not output.exists():
            shutil.copyfile(path, output)
        return {"image": "media-viewer-cache/" + output.name, "width": 800, "height": 600}
    if not output.exists():
        call(["/usr/bin/sips", "-s", "format", "png", "--resampleHeightWidthMax", "2000", path, "--out", output])
    sizes = call(["/usr/bin/sips", "-g", "pixelWidth", "-g", "pixelHeight", output])
    values = {}
    for line in sizes.splitlines():
        if ":" in line:
            name, value = line.strip().split(":", 1)
            if name in {"pixelWidth", "pixelHeight"}:
                values[name] = int(value)
    return {"image": "media-viewer-cache/" + output.name, "width": values["pixelWidth"], "height": values["pixelHeight"]}


def inspect(path, page=1):
    result = {"file": str(path), "name": path.name, "extension": path.suffix.lstrip("."),
              "kind": kind(path), "bytes": path.stat().st_size}
    if result["kind"] in {"image", "pdf"}:
        result.update(cached_image(path, page))
    elif result["kind"] == "file":
        with path.open("rb") as f:
            data = f.read(TEXT_LIMIT + 1)
        try:
            if b"\0" not in data:
                decoder = codecs.getincrementaldecoder("utf-8")()
                result["text"] = decoder.decode(data[:TEXT_LIMIT], final=len(data) <= TEXT_LIMIT)
                if len(data) > TEXT_LIMIT:
                    result["text"] += "\n… preview truncated at 400 KB"
                result["kind"] = "text"
        except UnicodeDecodeError:
            pass
    return result


def main():
    parser = argparse.ArgumentParser(description="Open local media inside Herdr")
    parser.add_argument("command", choices=["open", "play", "inspect", "kind", "external", "remember", "recent"])
    parser.add_argument("file", nargs="?")
    parser.add_argument("--label")
    parser.add_argument("--space")
    parser.add_argument("--page", type=int, default=1)
    args = parser.parse_args()
    try:
        if args.command == "recent":
            print(json.dumps(recent_items()))
            return 0
        if not args.file:
            parser.error("a local file is required")
        path = local_file(args.file)
        if args.command == "open":
            result = open_file(path, args.space)
            remember(path)
        elif args.command == "remember":
            result = remember(path, args.label)
        elif args.command == "play":
            play(path)
            return 0
        elif args.command == "inspect":
            result = inspect(path, args.page)
        elif args.command == "kind":
            result = {"kind": kind(path)}
        else:
            call(["/usr/bin/open", path])
            result = {"ok": True}
        print(json.dumps(result))
        return 0
    except (ValueError, OSError, subprocess.SubprocessError) as e:
        print(str(e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
