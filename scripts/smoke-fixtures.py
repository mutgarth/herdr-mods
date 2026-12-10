#!/usr/bin/python3
"""Generate non-private acceptance files outside the checkout."""
from pathlib import Path
import subprocess

folder = Path.home() / "Library/Caches/herdr-mods/fixtures"
folder.mkdir(parents=True, exist_ok=True)
objects = [b"<< /Type /Catalog /Pages 2 0 R >>",
           b"<< /Type /Pages /Kids [3 0 R 5 0 R] /Count 2 >>"]
for i, text in enumerate(["Herdr PDF page ONE", "Herdr PDF page TWO"]):
    content = ("BT /F1 28 Tf 40 180 Td (" + text + ") Tj ET").encode()
    stream_id = 4 + i * 2
    objects.extend([
        ("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 480 300] /Resources << /Font << /F1 7 0 R >> >> /Contents " + str(stream_id) + " 0 R >>").encode(),
        b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"\nendstream"])
objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
pdf = b"%PDF-1.4\n"
offsets = [0]
for i, obj in enumerate(objects, 1):
    offsets.append(len(pdf))
    pdf += str(i).encode() + b" 0 obj\n" + obj + b"\nendobj\n"
xref = len(pdf)
pdf += b"xref\n0 8\n0000000000 65535 f \n"
pdf += b"".join(("%010d 00000 n \n" % n).encode() for n in offsets[1:])
pdf += b"trailer\n<< /Size 8 /Root 1 0 R >>\nstartxref\n" + str(xref).encode() + b"\n%%EOF\n"
(folder / "two pages.pdf").write_bytes(pdf)
(folder / "unicode text.txt").write_text("Herdr media preview\nUnicode: edição, vídeo, 日本語\n")
ffmpeg = "/opt/homebrew/bin/ffmpeg"
subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                "testsrc2=size=640x360:rate=24", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                "-t", "5", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-y", str(folder / "test video.mp4")], check=True)
for name, extra in [("test image.png", ["-frames:v", "1"]),
                    ("test animation.gif", ["-t", "2", "-vf", "fps=6,scale=320:-1"]),
                    ("test audio.wav", ["-vn"])]:
    subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-i", str(folder / "test video.mp4"),
                    *extra, "-y", str(folder / name)], check=True)
print(folder)
