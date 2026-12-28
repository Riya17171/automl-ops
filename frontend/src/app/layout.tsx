import type { Metadata } from "next";

import { Nav } from "@/components/nav";

import "./globals.css";

export const metadata: Metadata = {
  title: { default: "AutoML Ops", template: "%s · AutoML Ops" },
  description: "Autonomous ML engineer: dataset and objective in, monitored model out.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className="bg-zinc-950 text-zinc-100 antialiased">
      <body className="min-h-dvh md:flex">
        <aside className="border-b border-zinc-800 p-4 md:sticky md:top-0 md:h-dvh md:w-60 md:shrink-0 md:border-b-0 md:border-r">
          <div className="mb-6 px-3">
            <p className="text-base font-semibold tracking-tight text-white">AutoML Ops</p>
            <p className="text-xs text-zinc-500">Autonomous ML engineer</p>
          </div>
          <Nav />
        </aside>
        <main className="flex-1 px-6 py-8 md:px-10">
          <div className="mx-auto max-w-5xl">{children}</div>
        </main>
      </body>
    </html>
  );
}
