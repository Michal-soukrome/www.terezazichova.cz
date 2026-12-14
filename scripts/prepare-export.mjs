// Post-build step for the static export in `out/`.
//
// 1. Original artwork is never published. Next copies everything under
//    public/ into out/, so the source JPEGs in out/images/{gallery,tvorba,ja}
//    are removed; only the generated WebP variants in out/optimized remain.
//    (images/og-image.jpg is kept: it is the social sharing image.)
//
// 2. Next.js 16 prefetch workaround. For a non-root route such as /cv the
//    static export writes the page's RSC payload to
//        out/cv/__next.cv/__PAGE__.txt
//    but the client router prefetches it from the flattened URL
//        /cv/__next.cv.__PAGE__.txt
//    On a static host that URL is a 404 (visible in the console and it makes
//    client-side navigation fall back to a full page load). We copy each
//    payload to the URL the client actually requests. If a future Next.js
//    already emits the flattened file the step does nothing; if neither file
//    exists the build fails instead of silently shipping broken prefetching.
//
// Usage: node scripts/prepare-export.mjs   (run from the repository root)
import { copyFile, readdir, stat, unlink } from "node:fs/promises";
import { join } from "node:path";

const exists = (path) => stat(path).then(() => true, () => false);

async function removeFiles(directory) {
  if (!(await exists(directory))) return;
  for (const entry of await readdir(directory, { withFileTypes: true })) {
    const path = join(directory, entry.name);
    if (entry.isDirectory()) await removeFiles(path);
    else if (entry.isFile()) await unlink(path);
    else throw new Error(`Unexpected export entry: ${path}`);
  }
}

for (const directory of ["gallery", "tvorba", "ja"]) {
  await removeFiles(join("out", "images", directory));
}

const routes = [];
for (const entry of await readdir("out", { withFileTypes: true })) {
  if (entry.isDirectory() && (await exists(join("out", entry.name, `__next.${entry.name}`)))) {
    routes.push(entry.name);
  }
}
if (routes.length === 0) {
  // Not fatal: the site still works, only client-side prefetching of the
  // route payloads would 404. Print what is there so the layout can be checked.
  const listing = [];
  const walk = async (directory, depth) => {
    for (const entry of await readdir(directory, { withFileTypes: true })) {
      if (entry.name === "_next" || entry.name === "optimized") continue;
      listing.push(`${"  ".repeat(depth)}${entry.name}${entry.isDirectory() ? "/" : ""}`);
      if (entry.isDirectory() && depth < 2) await walk(join(directory, entry.name), depth + 1);
    }
  };
  await walk("out", 0);
  console.warn(
    "prepare-export: no `<route>/__next.<route>/` directories found in out/, " +
      "so no prefetch payloads were copied. Contents of out/:\n" + listing.join("\n"),
  );
  process.exit(0);
}

for (const route of routes) {
  const nested = join("out", route, `__next.${route}`, "__PAGE__.txt");
  const flattened = join("out", route, `__next.${route}.__PAGE__.txt`);
  if (await exists(flattened)) continue;
  if (!(await exists(nested))) {
    throw new Error(`Missing page payload for /${route}: expected ${nested}`);
  }
  await copyFile(nested, flattened);
}
