# SEO and social sharing

The root layout defines Czech metadata, robots directives, social cards, the
site URL, icons and the web manifest. `/cv` and `/tvorba` set their own
canonical and Open Graph URLs. The current sharing image is
`public/images/og-image.jpg` (2560 × 1707), and is retained in the static
export. `/cv` also provides its own title and description.

After deployment, check the page source for each route's canonical URL and
Open Graph tags, and check the sharing image and icons resolve on the custom
domain. Social networks may cache previews; use their debugging tools to
refresh them. Search appearance is not guaranteed by metadata.
