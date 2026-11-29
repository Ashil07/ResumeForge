"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { auth } from "@/lib/api";

import { ThemeToggle } from "./ThemeToggle";
import { Wordmark } from "./Wordmark";

const LINKS = [
  { href: "/dashboard", label: "Overview" },
  { href: "/profile", label: "Career profile" },
  { href: "/jobs", label: "Jobs" },
  { href: "/history", label: "Applications" },
];

export function Nav() {
  const pathname = usePathname();
  const router = useRouter();
  const [open, setOpen] = useState(false);

  useEffect(() => setOpen(false), [pathname]);

  if (pathname === "/login" || pathname === "/register") {
    return (
      <header className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
        <Wordmark />
        <ThemeToggle />
      </header>
    );
  }

  const isActive = (href: string) =>
    pathname === href || pathname.startsWith(`${href}/`) || (href === "/jobs" && pathname.startsWith("/studio"));

  function signOut() {
    auth.clear();
    router.replace("/login");
  }

  return (
    <header className="sticky top-0 z-30 border-b border-[var(--line)] bg-[color-mix(in_srgb,var(--bg)_88%,transparent)] backdrop-blur">
      <nav className="mx-auto flex h-14 max-w-6xl items-center gap-6 px-4 sm:px-6" aria-label="Main">
        <Wordmark href="/dashboard" />
        <ul className="hidden items-center gap-1 md:flex">
          {LINKS.map((l) => (
            <li key={l.href}>
              <Link
                href={l.href}
                aria-current={isActive(l.href) ? "page" : undefined}
                className={`rounded-md px-3 py-1.5 text-[14.5px] transition-colors ${
                  isActive(l.href)
                    ? "bg-[var(--accent-soft)] font-medium text-[var(--fg)]"
                    : "text-[var(--muted)] hover:text-[var(--fg)]"
                }`}
              >
                {l.label}
              </Link>
            </li>
          ))}
        </ul>
        <div className="ml-auto flex items-center gap-1">
          <ThemeToggle />
          <button
            className="hidden rounded-md px-3 py-1.5 text-[14.5px] text-[var(--muted)] hover:text-[var(--fg)] md:block"
            onClick={signOut}
          >
            Sign out
          </button>
          <button
            className="inline-flex h-9 w-9 items-center justify-center rounded-md text-[var(--fg)] md:hidden"
            aria-label={open ? "Close menu" : "Open menu"}
            aria-expanded={open}
            aria-controls="mobile-menu"
            onClick={() => setOpen((o) => !o)}
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" aria-hidden>
              {open ? <path d="M6 6l12 12M18 6 6 18" strokeLinecap="round" /> : <path d="M4 7h16M4 12h16M4 17h10" strokeLinecap="round" />}
            </svg>
          </button>
        </div>
      </nav>
      {open && (
        <div id="mobile-menu" className="border-t border-[var(--line)] bg-[var(--bg)] md:hidden">
          <ul className="mx-auto max-w-6xl px-2 py-2">
            {LINKS.map((l) => (
              <li key={l.href}>
                <Link
                  href={l.href}
                  aria-current={isActive(l.href) ? "page" : undefined}
                  className={`block rounded-md px-3 py-3 text-base ${
                    isActive(l.href) ? "bg-[var(--accent-soft)] font-medium" : "text-[var(--fg)]"
                  }`}
                >
                  {l.label}
                </Link>
              </li>
            ))}
            <li>
              <button className="block w-full rounded-md px-3 py-3 text-left text-base text-[var(--muted)]" onClick={signOut}>
                Sign out
              </button>
            </li>
          </ul>
        </div>
      )}
    </header>
  );
}
