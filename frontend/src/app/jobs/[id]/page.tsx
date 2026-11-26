"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { api } from "@/lib/api";
import type { Application, GapItem, GapLabel } from "@/lib/types";
import { useRequireAuth } from "@/lib/useRequireAuth";

const LABEL: Record<GapLabel, { text: string; className: string }> = {
  matched: { text: "Matched", className: "bg-[var(--accent)] text-[var(--accent-fg)]" },
  partial: { text: "Partial", className: "border border-[var(--warn)] text-[var(--warn)]" },
  missing: { text: "Missing", className: "border border-[var(--line)] text-[var(--muted)]" },
};

export default function JobDetailPage() {
  const ready = useRequireAuth();
  const router = useRouter();
  const { id } = useParams<{ id: string }>();
  const [app, setApp] = useState<Application | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (ready) api<Application>(`/applications/${id}`).then(setApp).catch((e) => setError(e.message));
  }, [ready, id]);

  async function reanalyse() {
    setBusy(true);
    setError(null);
    try {
      setApp(await api<Application>(`/applications/${id}/analyze`, { method: "POST" }));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Analysis failed");
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (!confirm("Delete this application?")) return;
    await api(`/applications/${id}`, { method: "DELETE" });
    router.replace("/jobs");
  }

  if (!ready) return null;
  if (error && !app) return <p className="text-[var(--danger)]">{error}</p>;
  if (!app) return <p className="text-[var(--muted)]">Loading…</p>;

  const report = app.analysis;
  const groups: GapLabel[] = ["missing", "partial", "matched"];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start gap-4">
        <div className="flex-1">
          <Link href="/jobs" className="text-sm text-[var(--muted)]">
            ← Job Analysis
          </Link>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight">{app.role ?? "Untitled role"}</h1>
          <p className="text-[var(--muted)]">{[app.company, app.status].filter(Boolean).join(" · ")}</p>
        </div>
        {report && (
          <Link href={`/studio/${id}`} className="btn text-sm">
            Generate tailored resume
          </Link>
        )}
        <button className="btn-ghost text-sm" onClick={reanalyse} disabled={busy}>
          {busy ? "Analysing…" : "Re-analyse"}
        </button>
        <button className="btn-ghost text-sm text-[var(--danger)]" onClick={remove}>
          Delete
        </button>
      </div>
      {error && <p className="text-sm text-[var(--danger)]">{error}</p>}

      {!report ? (
        <div className="card">
          <p>This job hasn&apos;t been analysed yet.</p>
          <button className="btn mt-3" onClick={reanalyse} disabled={busy}>
            Analyse now
          </button>
        </div>
      ) : (
        <>
          <section className="grid gap-4 sm:grid-cols-4">
            <div className="card sm:col-span-1">
              <p className="text-sm text-[var(--muted)]">Profile fit</p>
              <p className="mt-1 text-4xl font-semibold tabular-nums">{report.gaps.fit_percent}%</p>
              <p className="mt-1 text-xs text-[var(--muted)]">Weighted by required vs preferred</p>
            </div>
            <div className="card sm:col-span-3">
              <p className="text-sm">
                <strong>{report.gaps.matched}</strong> matched · <strong>{report.gaps.partial}</strong>{" "}
                partial · <strong>{report.gaps.missing}</strong> missing
              </p>
              <p className="mt-2 text-sm text-[var(--muted)]">
                Analysed with {report.jd.method === "llm" ? "the AI analyzer" : "keyword rules (no LLM key set)"}
                {report.jd.analysis.seniority !== "unknown" && ` · ${report.jd.analysis.seniority} level`}
              </p>
              {[...report.jd.warnings,
                ...(report.gaps.unembedded_items
                  ? [`${report.gaps.unembedded_items} profile items aren't indexed yet, so they were only searched by keyword.`]
                  : []),
              ].map((w) => (
                <p key={w} className="mt-1 text-sm text-[var(--warn)]">
                  ⚠ {w}
                </p>
              ))}
            </div>
          </section>

          {groups.map((label) => {
            const items = report.gaps.items.filter((g) => g.label === label);
            if (!items.length) return null;
            return (
              <section key={label} className="card">
                <h2 className="font-medium">
                  {label === "missing" ? "Not found in your profile" : label === "partial" ? "Related evidence" : "Proven by your profile"}
                </h2>
                <ul className="mt-3 space-y-3">
                  {items.map((g) => (
                    <GapRow key={g.requirement.id} gap={g} />
                  ))}
                </ul>
              </section>
            );
          })}
        </>
      )}
    </div>
  );
}

function GapRow({ gap }: { gap: GapItem }) {
  const [open, setOpen] = useState(false);
  const r = gap.requirement;
  const style = LABEL[gap.label];
  return (
    <li>
      <div className="flex flex-wrap items-center gap-2">
        <span className={`rounded-full px-2 py-0.5 text-xs ${style.className}`}>{style.text}</span>
        <span className="font-medium">{r.name}</span>
        {r.aliases.length > 0 && <span className="text-sm text-[var(--muted)]">or {r.aliases.join(", ")}</span>}
        <span className="text-xs text-[var(--muted)]">
          {r.priority} · {r.category.replace("_", " ")}
        </span>
        {gap.evidence.length > 0 && (
          <button className="ml-auto text-sm text-[var(--accent)]" onClick={() => setOpen(!open)}>
            {open ? "Hide evidence" : `Evidence (${gap.evidence.length})`}
          </button>
        )}
      </div>
      {gap.question && <p className="mt-1 text-sm text-[var(--muted)]">{gap.question}</p>}
      {open && (
        <ul className="mt-2 space-y-1 border-l-2 border-[var(--line)] pl-3 text-sm">
          {gap.evidence.map((e) => (
            <li key={e.evidence_id}>
              <span className="tabular-nums text-[var(--muted)]">{e.score.toFixed(2)}</span>{" "}
              {e.snippet}{" "}
              <code className="text-xs text-[var(--muted)]">{e.evidence_id}</code>
              {e.keyword_match && <span className="ml-1 text-xs text-[var(--accent)]">named explicitly</span>}
            </li>
          ))}
        </ul>
      )}
    </li>
  );
}
