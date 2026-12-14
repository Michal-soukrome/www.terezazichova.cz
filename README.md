# Tereza Zichová portfolio

Next.js portfolio with the routes `/`, `/cv`, and `/tvorba`. The galleries,
filters and lightboxes run in the browser; there is no contact form or server API.

## Development

Requires Node.js 20.9 or newer, Python 3.10 or newer and npm.

```bash
npm ci
python -m pip install -r requirements-images.txt
python scripts/optimize_images.py
npm run dev
```

Run the optimizer again after changing artwork or changing its quality:
`npm run images` (or `python scripts/optimize_images.py --quality 85`). Originals stay in
`public/images`; generated files and the manifest are ignored by Git.
See [Image optimization](docs/guides/IMAGE_OPTIMIZATION.md) for details.

## Checks

```bash
npm run lint        # 0 errors; a few unused-variable warnings remain
npx tsc --noEmit
npm test            # export-step and image-pipeline tests (Node + Python)
npm run build && npm run serve:export   # http://localhost:4173
```

`serve:export` serves `out/` with Render's route rewrites and a real 404, so
it shows what the static host will do.

## Production and Render

The site exports static files to `out`. Build locally after generating images:

```bash
npm run build
```

`npm start` is not used for a static export. Serve `out` with a static server
that supports the route rewrites in `render.yaml`; do not use an SPA fallback.
To deploy, create a Render **Blueprint** from this repository and choose the
desired branch. Alternatively create a **Static Site** with:

- Build command: `python3 -m pip install --upgrade --target .python-deps -r requirements-images.txt && PYTHONPATH=.python-deps python3 scripts/optimize_images.py && npm ci && npm run build`
- Publish directory: `out`
- Environment: `NODE_VERSION=22.23.1`, `PYTHON_VERSION=3.12.10`,
  `NEXT_TELEMETRY_DISABLED=1`.
- Add the four route rewrites and the two cache headers from `render.yaml`
  in the Render dashboard. No application secrets are required.

Test the Render-provided URL before moving the domain, using the
[preview checklist](docs/guides/RENDER_DEPLOYMENT_CHECKLIST.md). In Render's custom-domain
settings add `terezazichova.cz`; Render also handles the `www` redirect. When
ready, follow Render's [current DNS instructions](https://render.com/docs/custom-domains)
at the DNS provider, verify the domain, wait for the TLS certificate, and test
both names and every route. Review existing DNS records first; do not remove
email-related records. DNS has not been changed by this migration.

Keep the existing Vercel deployment and DNS records available until the Render
site is verified. For rollback, restore the previous DNS records and wait for
propagation; if deploying code back to Vercel, use the pre-migration commit
and its original build configuration. Existing browser service workers may
temporarily retain cached pages; reload online to pick up the replacement.

The production build fetches Google fonts and installs packages, so build
network access is required. Render's included bandwidth/build quotas still
apply. Google Tag Manager remains enabled; Vercel Analytics and Speed Insights
are removed. Responsive variants go up to 1920 pixels; the lightbox zoom mode loads a
separate variant of up to 2560 pixels, only on demand.
The original social-sharing JPEG remains published at `/images/og-image.jpg`.

## Checks

```bash
python -m unittest discover -s scripts -p "test_*.py"
node --test scripts/test-prepare-export.mjs
npm run lint
npx tsc --noEmit
npm run build
```

See the [migration report](docs/guides/RENDER_MIGRATION.md),
[PWA](docs/guides/PWA_GUIDE.md) and [SEO](docs/guides/SEO_GUIDE.md).
