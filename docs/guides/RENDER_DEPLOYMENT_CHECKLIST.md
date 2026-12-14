# Render preview checklist (before moving the domain)

Do all of this on the temporary `*.onrender.com` URL. Do not touch DNS or the
Vercel project until every box is ticked.

## Create the preview

1. Render dashboard > **New > Blueprint**, pick this repository and the
   `render_redeploy` branch. Render reads `render.yaml` (static site,
   publish directory `out`, Node 22.23.1, Python 3.12.10).
2. Wait for the build. It installs Pillow, runs `scripts/optimize_images.py`,
   `npm ci` and `npm run build`. Expected: a successful deploy, no secrets or
   environment variables beyond those in `render.yaml`.
3. Confirm in **Settings > Redirects/Rewrites** the four rewrites
   (`/cv`, `/cv/`, `/tvorba`, `/tvorba/` to the `.html` files) and in
   **Headers** the two immutable cache headers exist. Add them manually if the
   Blueprint did not apply them. Do **not** add a catch-all `/*` rewrite.

## Verify (replace `$URL`)

- [ ] `$URL/`, `$URL/cv`, `$URL/tvorba`, `$URL/cv/` return 200 and each also
      works after a browser refresh and when opened directly in a new tab.
- [ ] `$URL/does-not-exist` returns 404 (not the home page).
- [ ] `$URL/images/gallery/01-ghmp-2025.jpg` returns 404 (originals are not
      published); `$URL/images/og-image.jpg` returns 200.
- [ ] `curl -I $URL/optimized/gallery/<any>.webp` shows
      `cache-control: public, max-age=31536000, immutable`; the same for a
      `/_next/static/...` file. HTML should not be immutable.
- [ ] DevTools > Network (disable cache): no request to `/_next/image`, no
      4xx/5xx, no console errors other than blocked trackers. Home loads
      2 WebP images on desktop and about 7 on a phone, not all 10.
- [ ] Click `Úvod`, `CV`, `Tvorba` in the sidebar: no full page reload, no 404
      for `__next.*.txt` prefetch files.
- [ ] Open a lightbox, use arrows/swipe/Esc; press the zoom button: only then
      a `-2560.webp` request appears.
- [ ] View source of each route: canonical and `og:url` match the route,
      `og:image` is `https://terezazichova.cz/images/og-image.jpg`. (It points
      at the production domain, so it resolves only after the domain move;
      check the file itself at `$URL/images/og-image.jpg`.)
- [ ] `$URL/manifest.json`, `favicon.ico` and the icons load; install prompt
      or DevTools > Application > Manifest shows no errors.
- [ ] Service worker: Application > Service Workers shows it activated;
      reload, go offline, previously visited routes still open.
- [ ] Google Tag Manager `GTM-5PD8635G` loads and a `collect` request is sent
      (use Tag Assistant). Hostname filters in GA/GTM may need the new domain.
- [ ] Compare a few artworks with the live Vercel site on a good display.
- [ ] Render dashboard: bandwidth/build quotas are acceptable for the plan.

## Move the domain

1. Lower the DNS TTL for `terezazichova.cz` and `www` a day ahead.
2. In Render > Settings > Custom Domains add `terezazichova.cz` and
   `www.terezazichova.cz`; follow Render's DNS instructions at the DNS
   provider. Keep MX/TXT (email) records untouched.
3. Wait for domain verification and the TLS certificate, then re-run the
   checklist on the real domain, including the Open Graph image in a sharing
   debugger.

## Rollback

* Before the DNS change: nothing to roll back (Vercel is still live).
* After: restore the previous A/CNAME records (note them before editing) and
  wait for the TTL. The Vercel project is unchanged; to redeploy it use the
  commit before the migration. Visitors with the new service worker get the
  old site after one online reload.
