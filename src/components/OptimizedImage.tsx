import type { ComponentProps } from "react";
import manifest from "../generated/images.json";

type Variant = { src: string; width: number; height: number };
type ImageEntry = {
  width: number;
  height: number;
  variants: Variant[];
  zoom?: Variant | null;
};

type Props = Omit<ComponentProps<"img">, "src" | "alt" | "width" | "height"> & {
  src: string;
  alt: string;
  fill?: boolean;
  priority?: boolean;
  /**
   * Use the high-resolution zoom variant (up to 2560px) instead of the
   * responsive srcset. Pass it only while the user is actively zooming so the
   * large file is never requested, preloaded or listed in a thumbnail srcset.
   */
  zoom?: boolean;
};

export default function OptimizedImage({
  src, alt, fill, priority, zoom, style, sizes = "100vw", ...props
}: Props) {
  const image = (manifest as Record<string, ImageEntry>)[src];
  if (!image || image.variants.length === 0) {
    throw new Error(`Missing optimized image: ${src}. Run the image optimizer.`);
  }
  const largest = image.variants[image.variants.length - 1];
  const zoomVariant = zoom ? image.zoom : null;
  return (
    // The exported variants replace Next's server-side image optimizer.
    // eslint-disable-next-line @next/next/no-img-element
    <img
      {...props}
      alt={alt}
      sizes={zoomVariant ? undefined : sizes}
      srcSet={
        zoomVariant
          ? undefined
          : image.variants.map((variant) => `${variant.src} ${variant.width}w`).join(", ")
      }
      src={(zoomVariant ?? largest).src}
      width={image.width}
      height={image.height}
      loading={props.loading ?? (priority ? "eager" : "lazy")}
      fetchPriority={props.fetchPriority ?? (priority ? "high" : "auto")}
      style={fill ? { position: "absolute", inset: 0, width: "100%", height: "100%", ...style } : style}
    />
  );
}
