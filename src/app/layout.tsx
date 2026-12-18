import type { Metadata, Viewport } from "next";
import "./globals.css";

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
};

export const metadata: Metadata = {
  title: "ChemAR | Strong vs Weak Acid WebAR",
  description:
    "Interactive WebAR Chemistry learning media for Strong vs Weak Acids, Brønsted-Lowry proton transfer, CaCO3 reaction, and Bromothymol Blue titration.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="id">
      <body>{children}</body>
    </html>
  );
}
