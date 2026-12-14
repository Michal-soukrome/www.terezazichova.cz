# PWA

The production webpack build generates a Workbox service worker
(`@ducanh2912/next-pwa`, configured in `next.config.ts`). It is disabled in
development.

* **Precached** (38 files, installed once per deployment): the JS/CSS bundles
  and the favicon/touch icons. Fonts, artwork and the social image are
  deliberately excluded, so a first visit downloads nothing it does not show.
* **Artwork variants** (`/optimized/*.webp`): cache-first for 30 days, max 150
  entries. File names contain a content hash, so a cached file is never stale
  and repeat views make no network request (verified: transfer size 0).
* **Fonts**: stale-while-revalidate, cached on first use.
* **Pages**: network-first (10 s timeout), so a redeployed page is picked up
  immediately online and the last visited copy is used offline.
* **Updates**: a changed `sw.js` installs, skips waiting and claims open pages;
  outdated precache entries are cleaned up. Visitors may need one reload to run
  the new worker.

The manifest and Android/Apple icons stay in `public`. To test: serve `out/`
(`npm run serve:export`), open DevTools > Application > Service Workers,
reload online, then go offline and navigate to a previously visited route.
Unvisited routes and images are not guaranteed offline.
