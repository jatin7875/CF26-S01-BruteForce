import type { Metadata } from 'next';
import { Inter, JetBrains_Mono } from 'next/font/google';
import './globals.css';

const inter = Inter({
  variable: '--font-inter',
  subsets: ['latin'],
});

const jetbrainsMono = JetBrains_Mono({
  variable: '--font-jetbrains-mono',
  subsets: ['latin'],
});

export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'),
  title: 'CityPulse — Intelligent City Event Fabric',
  description: 'A real-time smart city incident command platform for correlated events, service routing, replay, provenance, and operational health.',
  openGraph: {
    title: 'CityPulse',
    description: 'Intelligent City Event Fabric',
    images: ['/og.png'],
  },
  twitter: {
    card: 'summary_large_image',
    title: 'CityPulse',
    description: 'Intelligent City Event Fabric',
    images: ['/og.png'],
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body
        className={`${inter.variable} ${jetbrainsMono.variable} antialiased`}
      >
        {children}
      </body>
    </html>
  );
}
