# Render migration report

Status: **ready for a Render preview deployment; not deployed, DNS untouched.**
Checklist: [RENDER_DEPLOYMENT_CHECKLIST.md](RENDER_DEPLOYMENT_CHECKLIST.md).

## Compatibility audit

| Finding | Resolution |
| --- | --- |
| All three routes (`/`, `/cv`, `/tvorba`) prerender; no API routes, server actions, auth or forms. Filters, zoom and gestures are client side. | `output: "export"` is safe; no functionality lost. |
| Next's default `/_next/image` needs a server. | Replaced by build-time WebP variants and `OptimizedImage`. |
| Vercel Analytics, Speed Insights; Netlify SPA rewrite (returned the home page for unknown URLs). | Removed; Render rewrites map only `/cv` and `/tvorba`, unknown paths 404. |
| Artwork page preloaded original JPEGs; unused preloader/loading components existed. | Preloading removed; unused components deleted (below). |
| Next.js 16 prefetches `/cv/__next.cv.__PAGE__.txt` but the export only writes `/cv/__next.cv/__PAGE__.txt`. | `scripts/prepare-export.mjs` copies the payload (see its header). Verified: without it the flattened file is absent after `next build`. |
| `/cv` canonical/OG pointed at `/vystavy`; `/tvorba` inherited the home canonical. | Fixed per route. |
| Service worker precached the social image and all 22 font files; images used stale-while-revalidate (revalidated on every view) with a 24 h limit. | Precache reduced to 38 shell files; artwork cache-first for 30 days. |

## What changed in this hardening round

* **Zoom variant:** up to 2560 px, only for sources wider than 1920 px (all 20
  current images qualify), requested only when zoom mode is activated. Not in
  any `srcset`, not preloaded.
* **Quality comparison:** see [IMAGE_OPTIMIZATION.md](IMAGE_OPTIMIZATION.md).
  Quality 85 retained.
* **Colour modes:** CMYK (with and without profile), palette, greyscale, 1-bit,
  alpha, 16-bit; unsupported modes fail with a clear error. New tests.
* **Pinned dependency:** `Pillow==11.3.0` (no transitive dependencies); Python
  3.12.10 pinned in `render.yaml`. Hash pinning (`--require-hashes`) was not
  added.
* **`sizes`:** corrected to the real column width (about 92 % of the viewport
  minus padding, and the sidebar on desktop). A 390 px @2x phone now fetches the
  768 px file instead of 1280 px.
* **Removed:** `ImageGallery`, `GallerySuspense`, `LoadingLink`,
  `RoutePreloader`, `SimpleRouteLoader`, `useImageLoading`, `lib/images.ts`
  (blur placeholder/priority helpers), the `ImageLoadStates` type and the
  starter SVGs `file/globe/next/vercel/window.svg`. None were imported.
* **Lint:** see below.
* **`prepare-export.mjs`:** routes are discovered instead of hard-coded, it
  tolerates Next already emitting the flattened file, and fails the build if a
  payload is missing. Five regression tests (`npm test`).
* **Tooling:** `npm test`, `npm run images`, `npm run serve:export`
  (static server that mimics Render's rewrites and cache headers).

## ESLint

Before this round: 10 errors and 99 warnings (the previous report's "16
warnings" was wrong: 83 of the warnings came from generated, git-ignored files
`public/sw.js` and `public/workbox-*.js`). All 10 errors were in code that
existed before the migration; none came from the image or export changes.

| Error | Origin | Fix |
| --- | --- | --- |
| `no-explicit-any` on `transformRef` (home, tvorba) | pre-existing | typed with `ReactZoomPanPinchRef` |
| `immutability`: keyboard effect used `navigateToNext/Previous` before they were declared (home x2, tvorba x2) | pre-existing | effect moved below the functions, no behaviour change |
| `set-state-in-effect` in `LoadingProvider` | pre-existing | loading state keyed to the path it started on |
| `set-state-in-effect` x1 in each of home/tvorba (write-only `isZoomed`) and the zoom-message effect on home | pre-existing, surfaced after the first fixes | write-only state deleted; message is shown from the activate handler |
| `purity` (`Math.random`) in `GallerySuspense`, `set-state-in-effect` in `RoutePreloader`, `SimpleRouteLoader` | pre-existing, unused files | files deleted |

Now: **0 errors, 11 warnings** (unused variables, one `exhaustive-deps` on each
page's keyboard effect), all pre-existing and left alone. Generated PWA files
are excluded from linting.

## Measured results (production build, served from `out/`)

Image storage: 20 originals = 93,559,033 bytes. Generated: 80 responsive
variants = 16,271,094 bytes (82.6 % smaller) plus 20 zoom variants =
13,317,190 bytes; all 100 files = 29,588,284 bytes (68.4 % smaller). The
whole `out/` directory is 32.7 MB; no source JPEG is in it. Visitors download
one file per displayed image, not all of them.

Images downloaded on first load without scrolling (Chrome 158, no service
worker):

| Viewport | `/` | `/tvorba` |
| --- | --- | --- |
| 1440 px @1x | 2 images, 467 KB (1280 px files) | 3 images, 1,021 KB |
| 1440 px @2x | 2 images, 919 KB (1920 px files) | 3 images, 2,140 KB |
| 390 px @2x phone | 7 images, 537 KB (768 px files) | 6 images, 770 KB |

For scale, the first two home originals alone are 6.2 MB, and the first three
`/tvorba` originals are 4.2 MB. The earlier note stands: `/tvorba` originals are
already web-sized JPEGs, so reductions there are smaller than on the gallery;
traffic compared with Vercel's optimizer was not measured and is not
guaranteed to fall.

Functional results (Chrome, desktop 1440x900 and mobile 390x844 @2x touch):

* All routes 200 directly, with trailing slash and after refresh; unknown path
  404; original artwork URLs 404; `/_next/image` 404 and never requested.
* 0 failed requests, 0 console errors, 0 page errors, no horizontal overflow
  on all 6 route/viewport combinations (service worker blocked for those runs).
* Client-side navigation between all three routes stayed in the same document;
  all prefetch payloads returned 200.
* Lightbox: open, arrow keys, Esc, zoom button (2560 px file requested only
  then, none before), wheel zoom to 1.6x on desktop; on mobile swipe left/right,
  pinch to 4x, reset, swipe down to close.
* Service worker: controls the page after reload, repeat views make no image
  request (transfer size 0), previously visited routes load offline in fresh
  navigations (3/3 runs), a changed `sw.js` activates without a waiting worker,
  and a changed page is served fresh online.
* Google Tag Manager loaded and a Google Analytics `collect` request was sent
  from `localhost`.
* From-scratch image generation reproduced an identical manifest.

## Not verified or remaining limitations

* Not tested on Render itself (CDN, header application, quotas, TLS, domain).
* Not tested on Safari/Firefox or a physical phone; gestures were simulated
  through Chrome DevTools touch events.
* Original ("full resolution") files are not served; zoom is capped at 2560 px.
  Sources are 2560 px wide for `/tvorba`, so those match the source; the
  gallery sources are 2000-8256 px wide.
* Quality was judged by PSNR and crops on a normal display, not calibrated
  hardware. CMYK without an embedded profile is converted approximately.
* Chrome logs "Unable to preventDefault inside passive event listener" 8 times
  on the home page during simulated mobile swipe-down. This comes from the
  existing `onTouchMove` handler; it did not break the gesture and was left
  unchanged.
* GTM/GA ran in a test session only; hostname filters in GA for the new domain
  and real analytics data are unverified. Cookie consent behaviour was not
  changed or reviewed.
* With the service worker active, Playwright `page.goto` between offline pages
  sometimes returned no response; fresh tabs worked every time, so this is
  treated as a test-tool artefact.
* `npm audit` advisories and `Pillow` hash pinning are out of scope.
* The copyright year is rendered at build time; rebuild after a year change.
* Open Graph URLs point to `https://terezazichova.cz`, so previews only work
  after the domain moves.

## Deploy and roll back

See the README and the [preview checklist](RENDER_DEPLOYMENT_CHECKLIST.md).
