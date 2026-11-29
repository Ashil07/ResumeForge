"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { api } from "@/lib/api";
import type { ApplicationSummary, CareerProfile, ProfileCompletion } from "@/lib/types";
import { SECTIONS } from "@/lib/types";
import { useRequireAuth } from "@/lib/useRequireAuth";
import { Loading } from "@/components/Working";

const SECTION_LABEL: Record<string, string> = {
  personal: "name and email",
  ...Object.fromEntries(SECTIONS.map((s) => [s.type, s.label.toLowerCase()])),
};

const STATUS_TEXT: Record<string, string> = {
  draft: "Not applied yet",
  applied: "Applied",
  interviewing: "Interviewing",
  offer: "Offer",
  rejected: "Not selected",
  withdrawn: "Withdrawn",
};

export default function Dashboard() {
  const ready = useRequireAuth();
  const [completion, setCompletion] = useState<ProfileCompletion | null>(null);
  const [profile, setProfile] = useState<CareerProfile | null>(null);
  const [apps, setApps] = useState<ApplicationSummary[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!ready) return;
    Promise.all([
      api<ProfileCompletion>("/profile/completion"),
      api<CareerProfile>("/profile"),
      api<ApplicationSummary[]>("/applications"),
    ])
      .then(([c, p, a]) => {
        setCompletion(c);
        setProfile(p);
        setApps(a);
      })
      .catch((e) => setError(e.message));
  }, [ready]);

  if (!ready) return null;
  if (error) return <p className="text-[var(--danger)]">Couldn&apos;t load your overview: {error}</p>;
  if (!completion || !profile) return <Loading label="Loading your overview" />;

  const evidence = profile.items.length;
  const first = profile.personal.name?.split(" ")[0];
  const missing = completion.missing.map((s) => SECTION_LABEL[s] ?? s);

  return (
    <div>
      <h1 className="h-page">{first ? `Good to see you, ${first}` : "Your overview"}</h1>
      <p className="lede mt-2">
        {evidence === 0
          ? "Start with your career profile. Every tailored resume is built from it, and nothing outside it."
          : "Your profile is the source for every resume. The more complete it is, the stronger each draft."}
      </p>

      <section className="mt-10 grid gap-8 border-y border-[var(--line)] py-8 sm:grid-cols-3 sm:gap-6">
        <div>
          <p className="text-[13.5px] text-[var(--muted)]">Profile completeness</p>
          <p className="serif num mt-1 text-[2.75rem] leading-none font-medium">
            {completion.percent}
            <span className="text-[1.25rem] text-[var(--muted)]">%</span>
          </p>
          <div className="mt-3 h-1 rounded-full bg-[var(--line)]" aria-hidden>
            <div className="h-1 rounded-full bg-[var(--fg)]" style={{ width: `${completion.percent}%` }} />
          </div>
        </div>
        <div>
          <p className="text-[13.5px] text-[var(--muted)]">Evidence in your profile</p>
          <p className="serif num mt-1 text-[2.75rem] leading-none font-medium">{evidence}</p>
          <p className="mt-3 text-[13.5px] text-[var(--muted)]">Projects, roles, bullets, skills and more</p>
        </div>
        <div>
          <p className="text-[13.5px] text-[var(--muted)]">Jobs analysed</p>
          <p className="serif num mt-1 text-[2.75rem] leading-none font-medium">{apps.length}</p>
          <p className="mt-3 text-[13.5px] text-[var(--muted)]">
            {apps.filter((a) => a.status !== "draft").length} applied or further along
          </p>
        </div>
      </section>

      <div className="mt-10 grid gap-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)]">
        <section>
          <h2 className="h-section">Next step</h2>
          {evidence === 0 ? (
            <>
              <p className="mt-2 text-[var(--muted)]">Import your current resume, or add your projects and experience by hand.</p>
              <Link href="/profile" className="btn mt-4">
                Build your profile
              </Link>
            </>
          ) : missing.length > 0 ? (
            <>
              <p className="mt-2 text-[var(--muted)]">Your profile has nothing for {missing.slice(0, 3).join(", ")} yet.</p>
              <div className="mt-4 flex flex-wrap gap-2">
                <Link href="/profile" className="btn-ghost">
                  Fill in your profile
                </Link>
                <Link href="/jobs" className="btn">
                  Analyse a job
                </Link>
              </div>
            </>
          ) : (
            <>
              <p className="mt-2 text-[var(--muted)]">Your profile covers every section. Paste a job description to tailor for it.</p>
              <Link href="/jobs" className="btn mt-4">
                Analyse a job
              </Link>
            </>
          )}
        </section>

        <section>
          <div className="flex items-baseline justify-between">
            <h2 className="h-section">Recent jobs</h2>
            {apps.length > 0 && (
              <Link href="/history" className="text-[13.5px] text-[var(--accent)] hover:underline">
                All applications
              </Link>
            )}
          </div>
          {apps.length === 0 ? (
            <p className="mt-2 text-[var(--muted)]">Jobs you analyse appear here with their fit.</p>
          ) : (
            <ul className="mt-3 divide-y divide-[var(--line)] border-y border-[var(--line)]">
              {apps.slice(0, 5).map((a) => (
                <li key={a.id}>
                  <Link href={`/jobs/${a.id}`} className="flex items-center gap-4 py-3 hover:bg-[var(--accent-soft)] sm:px-2">
                    <div className="min-w-0 flex-1">
                      <p className="truncate font-medium">{a.role ?? "Untitled role"}</p>
                      <p className="truncate text-[13.5px] text-[var(--muted)]">
                        {a.company ? `${a.company}, ` : ""}
                        {STATUS_TEXT[a.status]?.toLowerCase() ?? a.status}
                      </p>
                    </div>
                    {a.fit_percent !== null && (
                      <span className="serif num text-[1.35rem]">
                        {a.fit_percent}
                        <span className="text-[13px] text-[var(--muted)]">%</span>
                      </span>
                    )}
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
