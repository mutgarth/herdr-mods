import { appHome, exec } from "herdr";
import { localFile } from "./link-policy.js";

export async function handleLink(click) {
  const file = localFile(click);
  if (!file) return "pass";
  const args = [appHome() + "/mods/media-viewer/helper.py", "open", file];
  if (click.source.space) args.push("--space", click.source.space);
  const result = await exec("/usr/bin/python3", args);
  if (result.code !== 0) throw new Error(result.stderr.trim() || "Could not open media");
  return "handled";
}
