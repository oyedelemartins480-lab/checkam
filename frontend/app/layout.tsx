import type { Metadata, Viewport } from "next";
import { Footer, Header } from "@/components/SiteChrome";
import { SWRegister } from "@/components/SWRegister";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Checkam: check if a link or message is a scam", template: "%s · Checkam" },
  description:
    "Paste a link or an SMS/WhatsApp message and find out in seconds if it's a scam. Built for Nigeria: fake bank alerts, BVN/NIN scams, fake grants, loans and jobs.",
  applicationName: "Checkam",
  openGraph: {
    title: "Checkam: before you click, check am",
    description: "Find out in seconds if a link or message is a scam.",
    type: "website",
  },
};

export const viewport: Viewport = {
  themeColor: "#f6f7fb",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className="antialiased">
      <body className="flex min-h-dvh flex-col">
        <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:bg-surface focus:px-3 focus:py-2">
          Skip to content
        </a>
        <Header />
        <main id="main" className="flex-1">
          {children}
        </main>
        <Footer />
        <SWRegister />
      </body>
    </html>
  );
}
