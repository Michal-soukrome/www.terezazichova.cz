import type { Metadata } from "next";

export const metadata: Metadata = {
  alternates: { canonical: "/tvorba" },
  openGraph: {
    title: "Tereza Zichová - Malba, kresba, grafika",
    description: "Grafika, malba a kresba Terezy Zichové.",
    url: "https://terezazichova.cz/tvorba",
    images: [{ url: "/images/og-image.jpg", width: 2560, height: 1707, alt: "Tereza Zichová - Portfolio" }],
  },
};

export default function TvorbaLayout({ children }: { children: React.ReactNode }) {
  return children;
}
