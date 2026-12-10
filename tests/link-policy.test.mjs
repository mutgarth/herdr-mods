import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const source = await readFile(new URL("../mods/media-viewer/link-policy.js", import.meta.url), "utf8");
const { localFile } = await import("data:text/javascript;base64," + Buffer.from(source).toString("base64"));
const click = (path, machine = null) => ({ link: { kind: "file", path }, source: { machine } });

test("verified local paths preserve spaces, Unicode and punctuation", () => {
  const path = "/tmp/edição; $(literal)/clip one.mp4";
  assert.equal(localFile(click(path)), path);
});

test("remote and unresolved links never become local paths", () => {
  for (const item of [click("/tmp/a.mp4", "remote"), click(null), click("relative.mp4"),
    click("/tmp/a\nb.mp4"), { link: { kind: "url", url: "file:///tmp/a.mp4" } }, null]) {
    assert.equal(localFile(item), null);
  }
});

test("manifest covers the advertised media types", async () => {
  const manifest = JSON.parse(await readFile(new URL("../mods/media-viewer/mod.json", import.meta.url)));
  const regex = new RegExp(manifest.link_handlers[0].pattern.replace("(?i)", ""), "i");
  for (const ext of ["MP4", "mov", "webm", "gif", "png", "jpeg", "pdf", "mp3", "txt"]) {
    assert.match("/tmp/file." + ext, regex);
  }
  assert.doesNotMatch("/tmp/file.mp4.exe", regex);
});
