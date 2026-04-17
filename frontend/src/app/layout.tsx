import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Cash Flow Advisor | UMHackathon 2026",
  description:
    "AI-powered decision intelligence for Malaysian micro-SMEs. Powered by Z.AI GLM.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
