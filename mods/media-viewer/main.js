import { View, div, image } from "gpui-kit";
import { v_flex, h_flex, Editor, EditorState } from "gpui-base";
import { appHome, checking, exec, pickFiles, props, theme, notify, nextCommand, watchFolder } from "herdr";

export default class MediaViewer extends View {
  init(_props, cx) {
    this.data = null;
    this.error = null;
    this.busy = false;
    this.page = 1;
    this.zoom = 1;
    this.editor = null;
    this.serial = 0;
    this.size = { width: 600, height: 500 };
    this.focus = cx.focus_handle();
    this.recent = [];
    this.closed = false;
    if (checking()) return;
    cx.spawn(async (cx) => {
      for (;;) {
        if (await nextCommand() === "focus") this.focus.focus();
      }
    });
    if (props()?.file) this.load(props().file, 1, cx);
    cx.spawn(async (cx) => {
      try {
        // The first read creates the state folder. Watch only this tiny folder;
        // new registered exports update the shelf without polling the terminal.
        for (;;) {
          const result = await this.helper(["recent"]);
          if (this.closed) return;
          if (result.code) throw new Error(result.stderr.trim());
          this.recent = JSON.parse(result.stdout);
          cx.notify();
          this.watch = watchFolder(appHome() + "/media-viewer-state");
          await this.watch;
          if (this.closed) return;
        }
      } catch (e) { if (!this.closed) { this.error = String(e.message || e); cx.notify(); } }
    });
  }

  helper(args) {
    return exec("/usr/bin/python3", [appHome() + "/mods/media-viewer/helper.py", ...args]);
  }

  choose(cx) {
    cx.spawn(async (cx) => {
      const files = await pickFiles({ prompt: "Open media in Herdr", multiple: false });
      if (files?.[0]) this.open(files[0], cx);
    });
  }

  open(file, cx) {
    // Videos use QuickTime; audio/GIF use the terminal player. Other media stay
    // in this native preview pane. No browser or upload is involved.
    cx.spawn(async (cx) => {
      try {
        const r = await this.helper(["kind", file]);
        if (r.code) throw new Error(r.stderr.trim());
        if (["video", "audio", "animation"].includes(JSON.parse(r.stdout).kind)) {
          const opened = await this.helper(["open", file]);
          if (opened.code) throw new Error(opened.stderr.trim());
        } else {
          const added = await this.helper(["remember", file]);
          if (added.code) throw new Error(added.stderr.trim());
          this.load(file, 1, cx);
        }
      } catch (e) { this.error = String(e.message || e); cx.notify(); }
    });
  }

  load(file, page, cx) {
    const serial = ++this.serial;
    this.busy = true;
    this.error = null;
    cx.notify();
    cx.spawn(async (cx) => {
      try {
        const r = await this.helper(["inspect", file, "--page", String(page)]);
        if (serial !== this.serial) return;
        if (r.code) throw new Error(r.stderr.trim() || "Could not preview this file");
        const data = JSON.parse(r.stdout);
        this.editor?.release();
        this.editor = null;
        this.data = data;
        this.page = data.page || 1;
        this.zoom = 1;
        if (data.text !== undefined) {
          const t = theme();
          this.editor = EditorState.new({ readonly: true, value: data.text,
            language: data.extension, soft_wrap: true,
            syntax: { keyword: t.ansi5, string: t.ansi2, comment: t.dim,
              function: t.ansi4, type: t.ansi3, number: t.ansi1 } });
        }
      } catch (e) { if (serial === this.serial) this.error = String(e.message || e); }
      finally { if (serial === this.serial) { this.busy = false; cx.notify(); } }
    });
  }

  button(id, label, action) {
    const t = theme();
    return div().id(id).px(10).py(6).rounded(5).bg(t.raised)
      .text_color(t.foreground).cursor_pointer().hover(s => s.bg(t.hover))
      .on_click((_e, cx) => action(cx)).child(label);
  }

  render() {
    const t = theme(), d = this.data;
    const top = h_flex().gap(8).p(12).items_center().flex_none()
      .child(div().font_semibold().flex_1().child(d?.name || "Media viewer"))
      .child(this.button("choose", "Open file…", cx => this.choose(cx)));
    const root = v_flex().id("root").size_full().min_h(0).bg(t.surface)
      .text_color(t.foreground).text_size(13).track_focus(this.focus)
      .on_size_change((size, cx) => { this.size = size; cx.notify(); })
      .on_drop((e, cx) => { if (e.paths?.[0]) this.open(e.paths[0], cx); })
      .child(top);
    if (d) root.child(div().px(12).pb(8).text_color(t.muted).truncate().child(d.file));
    if (this.error) root.child(div().p(12).text_color(t.blocked).child(this.error));
    if (this.busy) return root.child(div().p(20).text_color(t.muted).child("Loading preview…"));
    if (!d) {
      const shelf = v_flex().id("media-shelf").flex_1().min_h(0).overflow_y_scrollbar().p(16).gap(12)
        .child("Click a file below to open it.")
        .child(div().text_color(t.muted).child("Video · audio · GIF · images · PDF · text"));
      for (const [i, item] of this.recent.entries()) {
        shelf.child(v_flex().id("recent-" + i).p(12).gap(6).rounded(6).bg(t.raised)
          .cursor_pointer().hover(s => s.bg(t.hover))
          .on_click((_e, cx) => this.open(item.file, cx))
          .child(div().font_semibold().truncate().child("▶  " + item.name))
          .when(item.kind === "video", el => el.child(div().text_color(t.accent).child("Open in QuickTime")))
          .child(div().text_color(t.muted).truncate().child(item.file)));
      }
      if (!this.recent.length) shelf.child("Drop a file here or choose Open file to add it.");
      shelf.child(div().text_color(t.muted).child("Videos open in QuickTime. Press Space to play or pause."));
      return root.child(shelf);
    }
    if (d.kind === "pdf") root.child(h_flex().gap(8).px(12).pb(8).items_center()
      .child(this.button("prev", "←", cx => { if (this.page > 1) this.load(d.file, this.page - 1, cx); }))
      .child(div().child(`Page ${this.page} / ${d.pages}`))
      .child(this.button("next", "→", cx => { if (this.page < d.pages) this.load(d.file, this.page + 1, cx); })));
    if (d.image) {
      root.child(h_flex().gap(8).px(12).pb(8).items_center()
        .child(this.button("out", "−", cx => { this.zoom = Math.max(.25, this.zoom / 1.25); cx.notify(); }))
        .child(this.button("fit", "Fit", cx => { this.zoom = 1; cx.notify(); }))
        .child(this.button("in", "+", cx => { this.zoom = Math.min(8, this.zoom * 1.25); cx.notify(); })));
      const fit = Math.min((this.size.width - 40) / d.width, (this.size.height - 180) / d.height);
      root.child(div().id("preview").flex_1().min_h(0).overflow_scroll().p(12)
        .child(image(d.image).w(Math.max(1, d.width * fit * this.zoom)).h(Math.max(1, d.height * fit * this.zoom))));
    } else if (this.editor) root.child(Editor.new(this.editor).flex_1().min_h(0));
    else if (["video", "audio", "animation"].includes(d.kind)) {
      root.child(div().p(12).child(this.button("play", d.kind === "video" ? "Open in QuickTime" : "Open player", cx => this.open(d.file, cx))));
    } else root.child(div().p(12).text_color(t.muted).child("No inline preview for this format."));
    root.child(h_flex().p(12).gap(8).items_center().flex_none()
      .child(div().flex_1().text_color(t.muted).child(`${d.kind} · ${(d.bytes / 1024).toFixed(1)} KB`))
      .child(this.button("external", "Open externally", cx => {
        cx.spawn(async () => {
          const r = await this.helper(["external", d.file]);
          if (r.code) notify({ title: "Could not open file", body: r.stderr, level: "error" });
        });
      })));
    return root;
  }

  close() { this.closed = true; this.watch?.cancel(); this.serial++; this.editor?.release(); }
}
