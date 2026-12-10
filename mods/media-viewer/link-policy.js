// A verified local path is required. Never reinterpret remote paths as local files.
export function localFile(click) {
  if (click?.link?.kind !== "file" || click?.source?.machine) return null;
  const path = click.link.path;
  return typeof path === "string" && path.startsWith("/") && !/[\x00-\x1f\x7f]/.test(path)
    ? path : null;
}
