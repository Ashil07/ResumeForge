"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { api, json } from "@/lib/api";
import { ANALYSIS_PHASES } from "@/lib/phases";
import type { Application, ApplicationSummary } from "@/lib/types";
import { useRequireAuth } from "@/lib/useRequireAuth";
import { Working } from "@/components/Working";

export default function JobsPage() {
  const ready = useRequireAuth();
  const router = useRouter();
  const [apps, setApps] = useState<ApplicationSummary[] | null>(null);
  const [jdText, setJdText] = useState("");
  const [company, setCompany] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (ready) api<ApplicationSummary[]>("/applications").then(setApps).catch((e) => setError(e.message));
  }, [ready]);

  async function analyse(create: () => Promise<Application>) {
    setError(null);
    try {
      setBusy("Saving the job description…");
      const created = await create();
      setBusy("Analysing requirements and searching your profile…");
      await api<Application>(`/applications/${created.id}/analyze`, { method: "POST" });
      router.push(`/jobs/${created.id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
      setBusy(null);
    }
  }

  function submitText(e: React.FormEvent) {
    e.preventDefault();
    analyse(() =>
      api<Application>("/applications", {
        method: "POST",
        body: json({ jd_text: jdText, company: company || null }),
      }),
    );
  }

  function submitFile(file: File) {
    const form = new FormData();
    form.append("file", file);
    if (company) form.append("company", company);
    analyse(() => api<Application>("/applications/from-file", { method: "POST", body: form }));
  }

  if (!ready) return null;
  return (
    <div className="space-y-6">
      <div>
        <h1 className="h-page">Job Analysis</h1>
        <p className="mt-1 text-[var(--muted)]">
          Paste a job description to see which requirements your profile already proves.
        </p>
      </div>

      <form onSubmit={submitText} className="card space-y-3">
        <input
          className="input"
          placeholder="Company (optional)"
          value={company}
          onChange={(e) => setCompany(e.target.value)}
        />
        <textarea
          className="input min-h-48 text-[15px] leading-relaxed"
          placeholder="Paste the full job description here…"
          value={jdText}
          onChange={(e) => setJdText(e.target.value)}
          minLength={50}
          required
        />
        {error && <p className="text-sm text-[var(--danger)]">{error}</p>}
        <div className="flex flex-wrap items-center gap-3">
          <button className="btn" disabled={!!busy || jdText.trim().length < 50}>
            {busy ? "Analysing…" : "Analyse"}
          </button>
          <label className="btn-ghost cursor-pointer text-sm">
            or upload a JD (PDF/DOCX)
            <input
              type="file"
              accept=".pdf,.docx"
              className="hidden"
              disabled={!!busy}
              onChange={(e) => e.target.files?.[0] && submitFile(e.target.files[0])}
            />
          </label>
        </div>
        {busy && <Working title="Analysing this job" phases={ANALYSIS_PHASES} className="mt-2" />}
      </form>

      <section className="card">
        <h2 className="h-section">Your applications</h2>
        {!apps ? (
          <p className="mt-2 text-sm text-[var(--muted)]">Loading…</p>
        ) : apps.length === 0 ? (
          <p className="mt-2 text-sm text-[var(--muted)]">No job descriptions analysed yet.</p>
        ) : (
          <ul className="mt-3 divide-y divide-[var(--line)]">
            {apps.map((a) => (
              <li key={a.id}>
                <Link href={`/jobs/${a.id}`} className="flex items-center gap-3 py-3 hover:opacity-80">
                  <div className="flex-1">
                    <p className="font-medium">{a.role ?? "Untitled role"}</p>
                    <p className="text-sm text-[var(--muted)]">
                      {[a.company, a.status, new Date(a.created_at).toLocaleDateString()]
                        .filter(Boolean)
                        .join(", ")}
                    </p>
                  </div>
                  {a.fit_percent !== null && (
                    <span className="text-lg font-semibold tabular-nums">{a.fit_percent}%</span>
                  )}
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
