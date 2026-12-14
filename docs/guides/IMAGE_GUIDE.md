# Adding artwork

1. Add the original image to `public/images/gallery` or `public/images/tvorba`.
   Keep the original in version control.
2. Add its path and descriptive text to `src/lib/artworks.ts` (home) or the
   artwork list in `src/app/tvorba/page.tsx`.
3. Generate variants with `python scripts/optimize_images.py`; see
   [Image optimization](IMAGE_OPTIMIZATION.md).
4. Run `npm run build`, then check the image and lightbox at mobile and desktop
   sizes. Generated assets are published; full-resolution artwork is not.
