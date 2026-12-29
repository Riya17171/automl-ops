"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

type Item = { label: string; href: string; ready: boolean; section?: string };

// Sections appear as "soon" until their milestone ships (see docs/DAILY_PLAN.md).
const ITEMS: Item[] = [
  { label: "Overview", href: "/", ready: true },
  // Until the list page lands, Datasets opens the upload page.
  { label: "Datasets", href: "/datasets/upload", section: "/datasets", ready: true },
  { label: "Experiments", href: "/experiments", ready: false },
  { label: "Models", href: "/models", ready: false },
  { label: "Monitoring", href: "/monitoring", ready: false },
];

export function Nav() {
  const pathname = usePathname();

  return (
    <nav aria-label="Main" className="flex flex-col gap-1">
      {ITEMS.map((item) => {
        if (!item.ready) {
          return (
            <span
              key={item.href}
              className="flex items-center justify-between rounded-md px-3 py-2 text-sm text-zinc-500"
            >
              {item.label}
              <span className="text-[10px] uppercase tracking-wide">soon</span>
            </span>
          );
        }
        const section = item.section ?? item.href;
        const active = section === "/" ? pathname === "/" : pathname.startsWith(section);
        return (
          <Link
            key={item.href}
            href={item.href}
            aria-current={active ? "page" : undefined}
            className={`rounded-md px-3 py-2 text-sm transition-colors ${
              active
                ? "bg-zinc-800 font-medium text-white"
                : "text-zinc-300 hover:bg-zinc-800/60 hover:text-white"
            }`}
          >
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}
