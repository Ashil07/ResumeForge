"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";

import { auth } from "@/lib/api";

const LINKS = [
  { href: "/", label: "Dashboard" },
  { href: "/profile", label: "My Career Profile" },
  { href: "/jobs", label: "Job Analysis" },
  { href: "/history", label: "History" },
];

export function Nav() {
  const pathname = usePathname();
  const router = useRouter();
  if (pathname === "/login" || pathname === "/register") return null;

  return (
    <header className="border-b border-[var(--line)] bg-[var(--panel)]">
      <nav className="mx-auto flex max-w-5xl items-center gap-6 px-4 py-3">
        <span className="font-semibold tracking-tight">ResumeForge</span>
        {LINKS.map((l) => (
          <Link
            key={l.href}
            href={l.href}
            className={
              (l.href === "/" ? pathname === "/" : pathname.startsWith(l.href)) ? "font-medium text-[var(--accent)]" : "text-[var(--muted)]"
            }
          >
            {l.label}
          </Link>
        ))}
        <button
          className="ml-auto text-sm text-[var(--muted)] hover:text-[var(--fg)]"
          onClick={() => {
            auth.clear();
            router.replace("/login");
          }}
        >
          Sign out
        </button>
      </nav>
    </header>
  );
}
