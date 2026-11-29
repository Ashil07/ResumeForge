"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { JdHighlight, type MarkInfo } from "@/components/JdHighlight";
import { api } from "@/lib/api";
import { ANALYSIS_PHASES } from "@/lib/phases";
import type { Application, GapItem, GapLabel } from "@/lib/types";
import { useRequireAuth } from "@/lib/useRequireAuth";
import { Loading, Working } from "@/components/Working";

const GROUPS: { label: GapLabel; title: string; color: string }[] = [
  { label: "missing", title: "Not in your profile yet", color: "var(--danger)" },
  { label: "partial", title: "Related evidence only", color: "var(--warn)" },
  { label: "matched", title: "Proven by your profile", color: "var(--ok)" },
];

export default function JobDetailPage() {
  const ready = useRequireAuth();
  const router = useRouter();
  const { id } = useParams<{ id: string }>();
  const [app, setApp] = useState<Application | null>(null);
  const [view, setView] = useState<"text" | "list">("text");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (ready) api<Application>(`/applications/${id}`).then(setApp).catch((e) => setError(e.message));
  }, [ready, id]);

  const info = useMemo(() => {
    const out: Record<string, MarkInfo> = {};
    for (const g of app?.analysis?.gaps.items ?? []) {
      out[g.requirement.id] = {
        name: g.requirement.name,
        label: g.label,
        priority: g.requirement.priority,
        evidence: g.evidence,
        question: g.question,
      };
    }
    return out;
  }, [app]);

  async function reanalyse() {
    setBusy(true);
    setError(null);
    try {
      setApp(await api<Application>(`/applications/${id}/analyze`, { method: "POST" }));
    } catch (e) {
      setError(e instanceof Error ? e.message : "The analysis failed. Try again.");
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (!confirm("Delete this job and every resume version made for it? This can't be undone.")) return;
    await api(`/applications/${id}`, { method: "DELETE" });
    router.replace("/jobs");
  }

  if (!ready) return null;
  if (error && !app) return <p className="text-[var(--danger)]">{error}</p>;
  if (!app) return <Loading label="Loading this job" />;

  const report = app.analysis;

  return (
    <div>
      <Link href="/jobs" className="text-[13.5px] text-[var(--muted)] hover:text-[var(--fg)]">
        All jobs
      </Link>
      <div className="mt-1 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0">
          <h1 className="h-page">{app.role ?? "Untitled role"}</h1>
          {app.company && <p className="mt-0.5 text-[var(--muted)]">{app.company}</p>}
        </div>
        <div className="flex flex-wrap gap-2">
          {report && (
            <Link href={`/studio/${id}`} className="btn">
              Write tailored resume
            </Link>
          )}
          <button className="btn-ghost" onClick={reanalyse} disabled={busy}>
            {busy ? "Analysing…" : report ? "Analyse again" : "Analyse"}
          </button>
        </div>
      </div>
      {error && (
        <p role="alert" className="mt-4 text-[14px] text-[var(--danger)]">
          {error}
        </p>
      )}
      {busy && (
        <Working
          title={report ? "Analysing this job again" : "Analysing this job"}
          phases={ANALYSIS_PHASES}
          className="mt-6"
        />
      )}

      {!report ? (
        <div className="mt-8 rounded-lg border border-dashed border-[var(--line-strong)] px-6 py-14 text-center">
          <p className="serif text-[1.25rem]">Not analysed yet</p>
          <p className="mt-2 text-[14px] text-[var(--muted)]">
            Analysing finds every requirement in the posting and searches your profile for proof.
          </p>
          <button className="btn mt-5" onClick={reanalyse} disabled={busy}>
            {busy ? "Analysing…" : "Analyse this job"}
          </button>
        </div>
      ) : (
        <>
          <section className="mt-8 grid gap-6 border-y border-[var(--line)] py-6 sm:grid-cols-[auto_1fr] sm:gap-10">
            <div>
              <p className="text-[13.5px] text-[var(--muted)]">Profile fit</p>
              <p className="serif num text-[3rem] leading-none font-medium">
                {report.gaps.fit_percent}
                <span className="text-[1.5rem] text-[var(--muted)]">%</span>
              </p>
            </div>
            <div className="space-y-2 text-[14.5px]">
              <p>
                <span className="num font-medium">{report.gaps.matched}</span> of {report.gaps.items.length} requirements{" "}
                {report.gaps.matched === 1 ? "is" : "are"} proven by your profile,{" "}
                <span className="num font-medium">{report.gaps.partial}</span>{" "}
                {report.gaps.partial === 1 ? "has" : "have"} related evidence, and{" "}
                <span className="num font-medium">{report.gaps.missing}</span>{" "}
                {report.gaps.missing === 1 ? "isn't" : "aren't"} covered yet.
              </p>
              <p className="text-[13.5px] text-[var(--muted)]">
                Required items count fully and nice-to-haves half.{" "}
                {report.jd.method === "llm"
                  ? "Requirements were read by the AI analyser."
                  : "Requirements were found with keyword rules, which only know common skills."}
              </p>
              {[
                ...report.jd.warnings,
                ...(report.gaps.unembedded_items
                  ? [`${report.gaps.unembedded_items} profile items aren't indexed yet, so they were matched by keyword only.`]
                  : []),
              ].map((w) => (
                <p key={w} className="text-[13.5px] text-[var(--warn)]">
                  {w}
                </p>
              ))}
            </div>
          </section>

          <div className="mt-8 flex items-center justify-between gap-4">
            <h2 className="h-section">{view === "text" ? "The job description, marked up" : "Requirement checklist"}</h2>
            <div className="inline-flex rounded-md border border-[var(--line-strong)] p-0.5 text-[13.5px]" role="tablist">
              {(
                [
                  ["text", "Marked up"],
                  ["list", "Checklist"],
                ] as const
              ).map(([v, label]) => (
                <button
                  key={v}
                  role="tab"
                  aria-selected={view === v}
                  className={`rounded px-3 py-1.5 ${view === v ? "bg-[var(--fg)] text-[var(--bg)]" : "text-[var(--muted)]"}`}
                  onClick={() => setView(v)}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          <div className="mt-5">
            {view === "text" ? (
              <div className="rounded-lg border border-[var(--line)] bg-[var(--panel)] p-5 sm:p-7">
                <JdHighlight text={app.jd_text} spans={app.jd_mentions} info={info} />
              </div>
            ) : (
              <div className="space-y-8">
                {GROUPS.map((group) => {
                  const items = report.gaps.items.filter((g) => g.label === group.label);
                  if (!items.length) return null;
                  return (
                    <section key={group.label}>
                      <h3 className="flex items-center gap-2 text-[14.5px] font-medium">
                        <span className="h-2 w-2 rounded-full" style={{ background: group.color }} aria-hidden />
                        {group.title}
                        <span className="num font-normal text-[var(--muted)]">{items.length}</span>
                      </h3>
                      <ul className="mt-3 divide-y divide-[var(--line)] border-y border-[var(--line)]">
                        {items.map((g) => (
                          <GapRow key={g.requirement.id} gap={g} />
                        ))}
                      </ul>
                    </section>
                  );
                })}
              </div>
            )}
          </div>

          <div className="mt-10 flex justify-end">
            <button className="text-[13.5px] text-[var(--danger)] hover:underline" onClick={remove}>
              Delete this job
            </button>
          </div>
        </>
      )}
    </div>
  );
}

function GapRow({ gap }: { gap: GapItem }) {
  const [open, setOpen] = useState(false);
  const r = gap.requirement;
  return (
    <li className="py-3">
      <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
        <span className="font-medium">{r.name}</span>
        {r.aliases.length > 0 && <span className="text-[13.5px] text-[var(--muted)]">or {r.aliases.join(", ")}</span>}
        <span className="text-[12.5px] text-[var(--faint)]">{r.priority === "required" ? "Required" : "Nice to have"}</span>
        {gap.evidence.length > 0 && (
          <button
            className="ml-auto text-[13.5px] text-[var(--accent)] hover:underline"
            aria-expanded={open}
            onClick={() => setOpen(!open)}
          >
            {open ? "Hide evidence" : `Evidence (${gap.evidence.length})`}
          </button>
        )}
      </div>
      {gap.question && <p className="mt-1 text-[14px] text-[var(--muted)]">{gap.question}</p>}
      {open && (
        <ul className="mt-2 space-y-1.5 border-l-2 border-[var(--line-strong)] pl-3">
          {gap.evidence.map((e) => (
            <li key={e.evidence_id} className="serif text-[14.5px] leading-snug">
              {e.snippet}
              <span className="ml-2 font-sans text-[12px] text-[var(--faint)]">
                {e.keyword_match ? "names it directly" : `similarity ${e.score.toFixed(2)}`}
              </span>
            </li>
          ))}
        </ul>
      )}
    </li>
  );
}
