#!/usr/bin/python3
"""Install only this personal mod; preserve existing Herdr layouts/settings."""
from pathlib import Path
import argparse
import importlib.util
import shutil
import subprocess

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("media", root / "mods/media-viewer/helper.py")
media = importlib.util.module_from_spec(spec)
spec.loader.exec_module(media)
parser = argparse.ArgumentParser()
parser.add_argument("--replace", action="store_true", help="Replace an existing copy of this mod")
args = parser.parse_args()
target = Path.home() / ".config/herdr-app/mods/media-viewer"
if target.exists() and not args.replace:
    raise SystemExit("media-viewer already exists. Review it, then use --replace to update.")
media.executable("mpv")
build = root / "build"
build.mkdir(exist_ok=True)
subprocess.run(["/usr/bin/swiftc", "-O", str(root / "mods/media-viewer/pdf.swift"),
                "-o", str(build / "pdf-render")], check=True)
target.mkdir(parents=True, exist_ok=True)
for file in (root / "mods/media-viewer").iterdir():
    if file.is_file():
        shutil.copy2(file, target / file.name)
shutil.copy2(build / "pdf-render", target / "pdf-render")
subprocess.run([media.executable("herdr-app"), "check", str(target)], check=True)
print("Installed:", target)
