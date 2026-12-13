import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-sans",
});

const mono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
});

export const metadata: Metadata = {
  title: "JARVIS Capital — Buffett · Munger · Ackman Equity & Options Terminal",
  description:
    "Institutional Top-5 Value, 3–6M Swing, and 3–12M Options intelligence powered by free public market data, SEC EDGAR, FRED, and Kev System One.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable} ${mono.variable}`}>
      <body className="min-h-screen font-sans ambient-mesh selection:bg-teal-400/20 selection:text-teal-200">
        {children}
      </body>
    </html>
  );
}
