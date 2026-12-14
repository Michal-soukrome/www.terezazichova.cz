This is a Next.js artist portfolio application with the following stack:

- Next.js 16 with App Router, static export (`output: "export"`) hosted on Render
- React with TypeScript
- Tailwind CSS for styling
- Framer Motion for animations
- Images: build-time WebP variants (scripts/optimize_images.py) rendered by src/components/OptimizedImage.tsx; never use next/image or /_next/image

Key features:

- Image gallery with masonry layout
- Responsive design
- Image optimization and lazy loading
- Artist portfolio sections
- SEO optimization

Development guidelines:

- Use TypeScript for all components
- Follow Next.js best practices
- Implement proper image optimization
- Ensure mobile-first responsive design
- Use semantic HTML and accessibility features
