import type { Metadata } from "next";

import "./globals.css";

export const metadata: Metadata = {
  title: "PipelineIQ Dashboard",
  description: "Lead visibility dashboard for PipelineIQ"
};

export default function RootLayout({
  children
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
