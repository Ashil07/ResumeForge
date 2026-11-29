"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { api } from "@/lib/api";
import type { CareerProfile, ProfileCompletion } from "@/lib/types";
import { SECTIONS } from "@/lib/types";
import { useRequireAuth } from "@/lib/useRequireAuth";

const SECTION_LABEL: Record<string, string> = {
  personal: "Name & email",
  ...Object.fromEntries(SECTIONS.map((s) => [s.type, s.label])),
};

export default function Dashboard() {
  const ready = useRequireAuth();
  const [completion, setCompletion] = useState<ProfileCompletion | null>(null);
  const [profile, setProfile] = useState<CareerProfile | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!ready) return;
    Promise.all([api<ProfileCompletion>("/profile/completion"), api<CareerProfile>("/profile")])
      .then(([c, p]) => {
        setCompletion(c);
        setProfile(p);
      })
      .catch((e) => setError(e.message));
  }, [ready]);

  if (!ready) return null;
  if (error) return <p className="text-[var(--danger)]">Couldn&apos;t load your profile: {error}</p>;
  if (!completion || !profile) return <p className="text-[var(--muted)]">Loading…</p>;

  const evidence = profile.items.length;
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold tracking-tight">
        {profile.personal.name ? `Hi, ${profile.personal.name.split(" ")[0]}` : "Dashboard"}
      </h1>

      <section className="grid gap-4 sm:grid-cols-2">
        <div className="card">
          <p className="text-sm text-[var(--muted)]">Profile completion</p>
          <p className="mt-1 text-4xl font-semibold">{completion.percent}%</p>
          <div className="mt-3 h-2 rounded-full bg-[var(--line)]">
            <div
              className="h-2 rounded-full bg-[var(--accent)] transition-[width]"
              style={{ width: `${completion.percent}%` }}
            />
          </div>
          {completion.missing.length > 0 && (
            <p className="mt-3 text-sm text-[var(--muted)]">
              Still missing: {completion.missing.map((s) => SECTION_LABEL[s] ?? s).join(", ")}
            </p>
          )}
        </div>
        <div className="card">
          <p className="text-sm text-[var(--muted)]">Evidence items</p>
          <p className="mt-1 text-4xl font-semibold">{evidence}</p>
          <p className="mt-3 text-sm text-[var(--muted)]">
            Every line in a generated resume will cite one of these. The more complete your
            profile, the better the tailoring.
          </p>
        </div>
      </section>

      <section className="card">
        <h2 className="font-medium">Next step</h2>
        <p className="mt-1 text-sm text-[var(--muted)]">
          {evidence === 0
            ? "Import your current resume or add your projects and experience by hand."
            : "Keep your profile up to date. Job analysis and resume generation arrive in Phase 2–3."}
        </p>
        <Link href="/profile" className="btn mt-4 inline-block">
          {evidence === 0 ? "Build my profile" : "Edit my profile"}
        </Link>
      </section>
    </div>
  );
}
