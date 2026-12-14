import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { mkdtemp, mkdir, readFile, readdir, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const script = fileURLToPath(new URL("./prepare-export.mjs", import.meta.url));

async function withExport(setup, run) {
  const root = await mkdtemp(join(tmpdir(), "portfolio-export-"));
  try {
    await setup(root);
    await run(root);
  } finally {
    await rm(root, { recursive: true, force: true });
  }
}

async function nestedPayload(root, route, content = route) {
  const directory = join(root, "out", route, `__next.${route}`);
  await mkdir(directory, { recursive: true });
  await writeFile(join(directory, "__PAGE__.txt"), content);
}

const prepare = (root) => execFileSync(process.execPath, [script], { cwd: root, stdio: "pipe" });

test("export excludes originals and exposes route prefetch payloads", async () => {
  await withExport(async (root) => {
    for (const directory of ["gallery", "tvorba", "ja"]) {
      await mkdir(join(root, "out", "images", directory), { recursive: true });
      await writeFile(join(root, "out", "images", directory, "original.jpg"), "original");
    }
    await writeFile(join(root, "out", "images", "og-image.jpg"), "social");
    for (const route of ["cv", "tvorba"]) await nestedPayload(root, route);
  }, async (root) => {
    prepare(root);
    for (const route of ["cv", "tvorba"]) {
      assert.equal(await readFile(join(root, "out", route, `__next.${route}.__PAGE__.txt`), "utf8"), route);
    }
    await assert.rejects(readFile(join(root, "out", "images", "gallery", "original.jpg")), { code: "ENOENT" });
    assert.equal(await readFile(join(root, "out", "images", "og-image.jpg"), "utf8"), "social");
  });
});

test("routes are discovered, so new pages get the prefetch payload too", async () => {
  await withExport(async (root) => {
    await nestedPayload(root, "vystavy", "new route");
    await mkdir(join(root, "out", "_next"), { recursive: true });
  }, async (root) => {
    prepare(root);
    assert.equal(await readFile(join(root, "out", "vystavy", "__next.vystavy.__PAGE__.txt"), "utf8"), "new route");
    assert.deepEqual((await readdir(join(root, "out", "_next"))).sort(), []);
  });
});

test("is idempotent and leaves a flattened file Next already emitted untouched", async () => {
  await withExport(async (root) => {
    await nestedPayload(root, "cv", "nested");
    await writeFile(join(root, "out", "cv", "__next.cv.__PAGE__.txt"), "emitted by next");
  }, async (root) => {
    prepare(root);
    prepare(root);
    assert.equal(await readFile(join(root, "out", "cv", "__next.cv.__PAGE__.txt"), "utf8"), "emitted by next");
  });
});

test("fails the build when a route payload is missing", async () => {
  await withExport(async (root) => {
    await mkdir(join(root, "out", "cv", "__next.cv"), { recursive: true });
  }, async (root) => {
    assert.throws(() => prepare(root), /Missing page payload for \/cv/);
  });
});

test("warns with a listing, but does not fail, when no route payload directories exist", async () => {
  await withExport((root) => mkdir(join(root, "out", "cv"), { recursive: true }), async (root) => {
    const result = spawnSync(process.execPath, [script], { cwd: root, encoding: "utf8" });
    assert.equal(result.status, 0);
    assert.match(result.stderr, /no `<route>\/__next\.<route>\/` directories/);
    assert.match(result.stderr, /cv\//);
  });
});
