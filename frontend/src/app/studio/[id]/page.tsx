"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { api } from "@/lib/api";
import { postSSE } from "@/lib/sse";
import type {
  Application,
  ClaimCheck,
  DraftBullet,
  GapQuestion,
  ProfileItem,
  RunSummary,
  RunView,
} from "@/lib/types";
import { useRequireAuth } from "@/lib/useRequireAuth";

interface TimelineEntry {
  node: string;
  summary: string;
}

export default function StudioPage() {
  const ready = useRequireAuth();
  const { id } = useParams<{ id: string }>();
  const [app, setApp] = useState<Application | null>(null);
  const [run, setRun] = useState<RunView | null>(null);
  const [timeline, setTimeline] = useState<TimelineEntry[]>([]);
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!ready) return;
    api<Application>(`/applications/${id}`).then(setApp).catch((e) => setError(e.message));
    api<RunSummary[]>(`/applications/${id}/runs`)
      .then((runs) => (runs[0] ? api<RunView>(`/runs/${runs[0].id}`).then(setRun) : null))
      .catch((e) => setError(e.message));
  }, [ready, id]);

  const stream = useCallback(async (path: string, body: unknown) => {
    setStreaming(true);
    setError(null);
    setTimeline([]);
    try {
      await postSSE(path, body, (event, data) => {
        if (event === "node") setTimeline((t) => [...t, data as TimelineEntry]);
        else if (event === "state") setRun(data as RunView);
        else if (event === "error") setError((data as { message: string }).message);
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Stream failed");
    } finally {
      setStreaming(false);
    }
  }, []);

  if (!ready) return null;
  if (!app) return <p className="text-[var(--muted)]">{error ?? "Loading…"}</p>;

  const checks = new Map((run?.validation?.checks ?? []).map((c) => [c.bullet_id, c]));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start gap-4">
        <div className="flex-1">
          <Link href={`/jobs/${id}`} className="text-sm text-[var(--muted)]">
            ← Job analysis
          </Link>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight">Resume Studio</h1>
          <p className="text-[var(--muted)]">{[app.role, app.company].filter(Boolean).join(" · ")}</p>
        </div>
        <button
          className="btn"
          disabled={streaming || run?.status === "needs_gap_answers" || run?.status === "in_review"}
          onClick={() => stream(`/applications/${id}/generate`, {})}
        >
          {run ? "Start a new run" : "Generate tailored resume"}
        </button>
      </div>
      {error && <p className="text-sm text-[var(--danger)]">{error}</p>}

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)]">
        <aside className="space-y-4">
          {(streaming || timeline.length > 0) && (
            <section className="card">
              <h2 className="font-medium">Agents</h2>
              <ol className="mt-2 space-y-1 text-sm">
                {timeline.map((t, n) => (
                  <li key={n} className="flex gap-2">
                    <span className="text-[var(--accent)]">✓</span>
                    {t.summary}
                  </li>
                ))}
                {streaming && <li className="text-[var(--muted)]">Working…</li>}
              </ol>
            </section>
          )}

          {run?.pending?.type === "gap_questions" && (
            <GapForm
              questions={run.pending.questions}
              disabled={streaming}
              onSubmit={(answers) => stream(`/runs/${run.id}/resume`, { gap_answers: answers })}
            />
          )}
          {run?.pending?.type === "review" && (
            <ReviewForm
              disabled={streaming}
              onSubmit={(review) => stream(`/runs/${run.id}/resume`, { review })}
            />
          )}
          {run?.status === "approved" && (
            <section className="card">
              <h2 className="font-medium">Approved ✓</h2>
              <p className="mt-1 text-sm text-[var(--muted)]">
                PDF/DOCX export and version history arrive in Phase 4.
              </p>
            </section>
          )}

          {run?.ats && (
            <section className="card">
              <div className="flex items-baseline justify-between">
                <h2 className="font-medium">Estimated ATS compatibility</h2>
                <span className="text-2xl font-semibold tabular-nums">{run.ats.total}</span>
              </div>
              <ul className="mt-3 space-y-2 text-sm">
                {run.ats.checks.map((c) => (
                  <li key={c.name}>
                    <div className="flex justify-between">
                      <span>{c.label}</span>
                      <span className="tabular-nums text-[var(--muted)]">
                        {c.score === null ? "after export" : `${Math.round(c.score * 100)}%`} ·{" "}
                        {Math.round(c.weight * 100)}%
                      </span>
                    </div>
                    {c.score !== null && (
                      <div className="mt-1 h-1.5 rounded-full bg-[var(--line)]">
                        <div className="h-1.5 rounded-full bg-[var(--accent)]" style={{ width: `${c.score * 100}%` }} />
                      </div>
                    )}
                  </li>
                ))}
              </ul>
              {run.ats.fixes.length > 0 && (
                <>
                  <h3 className="mt-4 text-sm font-medium">Suggested fixes</h3>
                  <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-[var(--muted)]">
                    {run.ats.fixes.slice(0, 6).map((f) => (
                      <li key={f}>{f}</li>
                    ))}
                  </ul>
                </>
              )}
              <p className="mt-3 text-xs text-[var(--muted)]">
                An estimate based on common ATS behaviour, not a guarantee for any specific company.
              </p>
            </section>
          )}

          {run && run.removed_bullets.length > 0 && (
            <section className="card">
              <h2 className="font-medium">Removed: not supported by your profile</h2>
              <ul className="mt-2 space-y-2 text-sm">
                {run.removed_bullets.map((r) => (
                  <li key={r.bullet.id}>
                    <s className="text-[var(--muted)]">{r.bullet.text}</s>
                    <p className="text-[var(--danger)]">{r.reason}</p>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </aside>

        <section className="card min-h-64">
          {!run?.draft ? (
            <p className="text-[var(--muted)]">
              {run?.pending?.type === "gap_questions"
                ? "Answer the questions to continue. Only what you confirm is added to your profile."
                : "Your tailored resume will appear here."}
            </p>
          ) : (
            <DraftPreview run={run} checks={checks} />
          )}
        </section>
      </div>
    </div>
  );
}

function DraftPreview({ run, checks }: { run: RunView; checks: Map<string, ClaimCheck> }) {
  const d = run.draft!;
  return (
    <article className="space-y-4">
      <p className="text-xs text-[var(--muted)]">
        {run.writer_method === "llm"
          ? `AI-tailored (round ${run.round}) · every line checked against your profile`
          : "Built from your own bullet points (set an LLM API key for AI rewriting)"}
      </p>
      <header>
        <h2 className="text-xl font-semibold">{d.name ?? "Your name"}</h2>
        <p className="text-sm text-[var(--muted)]">{d.contact.join(" | ")}</p>
      </header>
      {d.summary && <BulletLine b={d.summary} check={checks.get(d.summary.id)} plain />}
      {d.skills.length > 0 && (
        <div>
          <h3 className="border-b border-[var(--line)] text-sm font-semibold uppercase tracking-wide">Skills</h3>
          <p className="mt-1 text-sm">{d.skills.join(", ")}</p>
        </div>
      )}
      {d.sections.map((s) => (
        <div key={s.name}>
          <h3 className="border-b border-[var(--line)] text-sm font-semibold uppercase tracking-wide">{s.name}</h3>
          {s.entries.map((e) => (
            <div key={e.item_id} className="mt-2">
              <div className="flex justify-between gap-3 text-sm">
                <span className="font-medium">{e.title}</span>
                {e.dates && <span className="whitespace-nowrap text-[var(--muted)]">{e.dates}</span>}
              </div>
              <ul className="mt-1 space-y-1">
                {e.bullets.map((b) => (
                  <BulletLine key={b.id} b={b} check={checks.get(b.id)} />
                ))}
              </ul>
            </div>
          ))}
        </div>
      ))}
    </article>
  );
}

function BulletLine({ b, check, plain }: { b: DraftBullet; check?: ClaimCheck; plain?: boolean }) {
  const partial = check?.verdict === "partially_supported";
  return (
    <li className={`group list-none text-sm ${plain ? "" : "pl-4 -indent-3"}`}>
      {!plain && "• "}
      {b.text}
      <span className="ml-2 hidden text-xs text-[var(--muted)] group-hover:inline">
        from {b.evidence_ids.join(", ")}
      </span>
      {partial && (
        <span className="ml-2 text-xs text-[var(--warn)]" title={check?.reason ?? ""}>
          ⚠ partly supported
        </span>
      )}
    </li>
  );
}

function GapForm({
  questions,
  disabled,
  onSubmit,
}: {
  questions: GapQuestion[];
  disabled: boolean;
  onSubmit: (answers: unknown[]) => void;
}) {
  const [answers, setAnswers] = useState<Record<string, { yes: boolean; details: string; parent: string }>>({});
  const [parents, setParents] = useState<ProfileItem[]>([]);
  useEffect(() => {
    api<{ items: ProfileItem[] }>("/profile").then((p) =>
      setParents(p.items.filter((i) => i.type === "project" || i.type === "experience")),
    );
  }, []);

  const set = (rid: string, patch: Partial<{ yes: boolean; details: string; parent: string }>) =>
    setAnswers((a) => {
      const current = a[rid] ?? { yes: false, details: "", parent: "" };
      return { ...a, [rid]: { ...current, ...patch } };
    });

  function submit() {
    onSubmit(
      questions.map((q) => {
        const a = answers[q.requirement_id];
        const yes = !!a?.yes && !!a.details.trim();
        return {
          requirement_id: q.requirement_id,
          name: q.name,
          has_experience: yes,
          details: yes ? a!.details.trim() : null,
          parent_id: yes && a!.parent ? a!.parent : null,
        };
      }),
    );
  }

  return (
    <section className="card space-y-4">
      <div>
        <h2 className="font-medium">A few questions before writing</h2>
        <p className="text-sm text-[var(--muted)]">
          The job mentions these, but your profile doesn&apos;t. Answer honestly: only what you
          confirm is added to your profile and used.
        </p>
      </div>
      {questions.map((q) => {
        const a = answers[q.requirement_id];
        return (
          <div key={q.requirement_id} className="space-y-2 text-sm">
            <p>{q.question}</p>
            <div className="flex gap-4">
              <label className="flex items-center gap-1">
                <input type="radio" checked={!!a?.yes} onChange={() => set(q.requirement_id, { yes: true })} /> Yes
              </label>
              <label className="flex items-center gap-1">
                <input type="radio" checked={!a?.yes} onChange={() => set(q.requirement_id, { yes: false })} /> No
              </label>
            </div>
            {a?.yes && (
              <>
                <textarea
                  className="input"
                  placeholder={`What did you do with ${q.name}?`}
                  value={a.details}
                  onChange={(e) => set(q.requirement_id, { details: e.target.value })}
                />
                <select
                  className="input"
                  value={a.parent}
                  onChange={(e) => set(q.requirement_id, { parent: e.target.value })}
                >
                  <option value="">Add as a skill (no specific project)</option>
                  {parents.map((p) => (
                    <option key={p.id} value={p.id}>
                      Add as a bullet under: {p.text}
                    </option>
                  ))}
                </select>
              </>
            )}
          </div>
        );
      })}
      <button className="btn" disabled={disabled} onClick={submit}>
        Continue
      </button>
    </section>
  );
}

function ReviewForm({
  disabled,
  onSubmit,
}: {
  disabled: boolean;
  onSubmit: (review: { action: "approve" | "revise"; feedback?: string }) => void;
}) {
  const [feedback, setFeedback] = useState("");
  return (
    <section className="card space-y-3">
      <h2 className="font-medium">Your review</h2>
      <textarea
        className="input text-sm"
        placeholder='Ask for changes, e.g. "make it one page"'
        value={feedback}
        onChange={(e) => setFeedback(e.target.value)}
      />
      <div className="flex gap-2">
        <button className="btn" disabled={disabled} onClick={() => onSubmit({ action: "approve" })}>
          Approve
        </button>
        <button
          className="btn-ghost"
          disabled={disabled || !feedback.trim()}
          onClick={() => onSubmit({ action: "revise", feedback })}
        >
          Request changes
        </button>
      </div>
    </section>
  );
}
