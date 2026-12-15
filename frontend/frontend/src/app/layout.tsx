import { ClerkProvider, Show, UserButton } from "@clerk/nextjs";
import type { Metadata, Viewport } from "next";
import { GeistSans } from "geist/font/sans";
import { Suspense } from "react";
import { AppChrome } from "@/components/app-chrome";
import { Providers } from "@/components/providers";
import { TimezoneSync } from "@/components/timezone-sync";
import "./globals.css";

export const metadata: Metadata = {
  title: "Pip",
  description: "A to-do list that keeps a small corgi alive.",
  appleWebApp: { capable: true, title: "Pip", statusBarStyle: "default" },
};

export const viewport: Viewport = {
  themeColor: "#059669",
  width: "device-width",
  initialScale: 1,
  // Lets the page use the whole screen on phones with a notch or home bar;
  // the bottom nav pads itself with env(safe-area-inset-bottom).
  viewportFit: "cover",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${GeistSans.variable} h-full antialiased`}>
      <body className="min-h-full bg-neutral-50 text-neutral-900">
        <ClerkProvider>
          <Providers>
            <header className="mx-auto flex max-w-md items-center justify-between px-4 py-4">
              <h1 className="text-lg font-bold">Pip</h1>
              {/* Show reads the session on the server, so Next.js 16 needs a
                  Suspense boundary around it. */}
              <Suspense>
                <Show when="signed-in">
                  <UserButton />
                </Show>
              </Suspense>
            </header>
            <main className="mx-auto max-w-md px-4 pb-28">{children}</main>
            <Suspense>
              <Show when="signed-in">
                <TimezoneSync />
                <AppChrome />
              </Show>
            </Suspense>
          </Providers>
        </ClerkProvider>
      </body>
    </html>
  );
}
