import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Výstavy - Tereza Zichová",
  description:
    "Přehled výstav a expozic Terezy Žichové. Vybrané výstavy napříč Evropou, galerie a umělecké projekty.",
  alternates: {
    canonical: "/cv",
  },
  openGraph: {
    title: "Výstavy - Tereza Zichová",
    description:
      "Přehled výstav a expozic Terezy Žichové. Vybrané výstavy napříč Evropou, galerie a umělecké projekty.",
    url: "https://terezazichova.cz/cv",
    images: [{ url: "/images/og-image.jpg", width: 2560, height: 1707, alt: "Tereza Zichová - Portfolio" }],
  },
  twitter: {
    card: "summary_large_image",
    title: "Výstavy - Tereza Zichová",
    description:
      "Přehled výstav a expozic Terezy Žichové. Vybrané výstavy napříč Evropou, galerie a umělecké projekty.",
    images: ["/images/og-image.jpg"],
  },
};

export default function ExhibitionsLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <>{children}</>;
}
