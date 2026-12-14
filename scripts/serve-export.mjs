// Minimal static server that mimics Render's static hosting for `out/`:
// the route rewrites and cache headers from render.yaml, a real 404 for
// unknown paths (no SPA fallback). Usage: node scripts/serve-export.mjs [port]
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { extname, join, normalize, resolve } from "node:path";

const root = resolve("out");
const port = Number(process.argv[2] ?? 4173);
const rewrites = { "/cv": "/cv.html", "/cv/": "/cv.html", "/tvorba": "/tvorba.html", "/tvorba/": "/tvorba.html" };
const types = {
  ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css",
  ".json": "application/json", ".txt": "text/plain; charset=utf-8", ".webp": "image/webp",
  ".jpg": "image/jpeg", ".png": "image/png", ".ico": "image/x-icon", ".svg": "image/svg+xml",
  ".woff2": "font/woff2", ".woff": "font/woff",
};

createServer(async (request, response) => {
  const url = new URL(request.url, "http://localhost");
  let path = rewrites[url.pathname] ?? decodeURIComponent(url.pathname);
  if (path.endsWith("/")) path += "index.html";
  const file = normalize(join(root, path));
  if (!file.startsWith(root)) { response.writeHead(403).end(); return; }
  try {
    const body = await readFile(file);
    const headers = { "Content-Type": types[extname(file)] ?? "application/octet-stream" };
    if (path.startsWith("/optimized/") || path.startsWith("/_next/static/")) {
      headers["Cache-Control"] = "public, max-age=31536000, immutable";
    }
    response.writeHead(200, headers).end(body);
  } catch {
    let body = "Not found";
    try { body = await readFile(join(root, "404.html")); } catch {}
    response.writeHead(404, { "Content-Type": "text/html; charset=utf-8" }).end(body);
  }
}).listen(port, () => console.log(`Serving ${root} on http://localhost:${port}`));
