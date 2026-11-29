"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { AgentGraph, deriveStates, type GraphEvent } from "@/components/AgentGraph";
import { AtsPanel } from "@/components/studio/AtsPanel";
import { DownloadMenu } from "@/components/studio/DownloadMenu";
import { EvidenceLens } from "@/components/studio/EvidenceLens";
import { GapForm, ReviewForm } from "@/components/studio/Forms";
import { Receipts } from "@/components/studio/Receipts";
import { citationNumber, findBullet, ResumeSheet } from "@/components/studio/ResumeSheet";
import { VersionPanel } from "@/components/VersionPanel";
import { api } from "@/lib/api";
import { postSSE } from "@/lib/sse";
import type { Application, CareerProfile, RunSummary, RunView } from "@/lib/types";
import { useRequireAuth } from "@/lib/useRequireAuth";

export default function StudioPage() {
  const ready = useRequireAuth();
  const { id } = useParams<{ id: string }>();
  const [app, setApp] = useState<Application | null>(null);
  const [run, setRun] = useState<RunView | null>(null);
  const [profile, setProfile] = useState<CareerProfile | null>(null);
  const [events, setEvents] = useState<GraphEvent[]>([]);
  const [streaming, setStreaming] = useState(false);
  const [selected, setSelected] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!ready) return;
    api<Application>(`/applications/${id}`).then(setApp).catch((e) => setError(e.message));
    api<RunSummary[]>(`/applications/${id}/runs`)
      .then((runs) => (runs[0] ? api<RunView>(`/runs/${runs[0].id}`).then(setRun) : null))
      .catch((e) => setError(e.message));
  }, [ready, id]);

  // The profile resolves evidence IDs to text in the evidence lens. Refresh it after
  // each run: confirmed gap answers add new items.
  useEffect(() => {
    if (ready) api<CareerProfile>("/profile").then(setProfile).catch(() => setProfile(null));
  }, [ready, run?.id, run?.status]);

  // A new run starts a fresh timeline; resuming the same run keeps its earlier steps.
  const stream = useCallback(async (path: string, body: unknown, fresh = false) => {
    setStreaming(true);
    setError(null);
    if (fresh) setEvents([]);
    setSelected(null);
    try {
      await postSSE(path, body, (event, data) => {
        if (event === "node") setEvents((t) => [...t, data as GraphEvent]);
        else if (event === "state") setRun(data as RunView);
        else if (event === "error") setError((data as { message: string }).message);
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : "The connection dropped. Reload to see where the run stopped.");
    } finally {
      setStreaming(false);
    }
  }, []);

  const closeLens = useCallback(() => setSelected(null), []);

  if (!ready) return null;
  if (!app) return <p className="text-[var(--muted)]">{error ?? "Loading…"}</p>;

  // While streaming, the stored run state is stale: what it was waiting for is being answered.
  const pending = streaming ? null : (run?.pending ?? null);
  const states = deriveStates({
    events,
    streaming,
    pending: pending?.type ?? null,
    finished: run?.status === "approved",
  });
  const writerRounds = events.filter((e) => e.node === "resume_writer").length;
  const checks = new Map((run?.validation?.checks ?? []).map((c) => [c.bullet_id, c]));
  const blocked = streaming || run?.status === "needs_gap_answers" || run?.status === "in_review";
  const showGraph = streaming || events.length > 0 || !!run;

  return (
    <div>
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0">
          <Link href={`/jobs/${id}`} className="text-[13.5px] text-[var(--muted)] hover:text-[var(--fg)]">
            Back to job analysis
          </Link>
          <h1 className="h-page mt-1">{app.role ?? "Untitled role"}</h1>
          {app.company && <p className="mt-0.5 text-[var(--muted)]">{app.company}</p>}
        </div>
        <div className="flex flex-wrap gap-2">
          <DownloadMenu applicationId={id} refreshKey={`${run?.id}:${run?.status}`} />
          <button className="btn" disabled={blocked} onClick={() => stream(`/applications/${id}/generate`, {}, true)}>
            {run ? "New draft" : "Write tailored resume"}
          </button>
        </div>
      </div>
      {error && (
        <p role="alert" className="mt-4 text-[14px] text-[var(--danger)]">
          {error}
        </p>
      )}

      <div className="mt-8 grid gap-8 lg:grid-cols-[17.5rem_minmax(0,1fr)] lg:gap-10">
        {/* Left: the agents and the score */}
        <aside className="order-2 space-y-8 lg:order-1">
          {showGraph ? (
            <section aria-labelledby="agents-title">
              <h2 id="agents-title" className="mb-4 text-[14.5px] font-medium">
                {streaming ? "Working on your draft" : pending ? "Waiting for you" : "How this draft was made"}
              </h2>
              <AgentGraph states={states} events={events} round={writerRounds || run?.round || 0} />
            </section>
          ) : (
            <p className="text-[14px] text-[var(--muted)]">
              ResumeForge will read the job, search your profile, ask about anything missing, then write and fact-check a
              draft.
            </p>
          )}
          {run?.ats && (
            <div className="border-t border-[var(--line)] pt-6">
              <AtsPanel ats={run.ats} />
            </div>
          )}
        </aside>

        {/* Right: what needs you, then the document */}
        <div className="order-1 min-w-0 space-y-6 lg:order-2">
          {pending?.type === "gap_questions" && (
            <GapForm
              questions={pending.questions}
              disabled={streaming}
              onSubmit={(answers) => stream(`/runs/${run!.id}/resume`, { gap_answers: answers })}
            />
          )}
          {pending?.type === "review" && (
            <ReviewForm disabled={streaming} onSubmit={(review) => stream(`/runs/${run!.id}/resume`, { review })} />
          )}

          {run?.draft ? (
            <>
              {run.validation && (
                <Receipts
                  checks={run.validation.checks}
                  removed={run.removed_bullets}
                  llmJudge={run.validation.llm_judge_used}
                />
              )}
              <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_15.5rem]">
                <ResumeSheet
                  draft={run.draft}
                  checks={checks}
                  selected={selected}
                  onSelect={(b) => setSelected((cur) => (cur === b ? null : b))}
                />
                <div className="xl:sticky xl:top-20 xl:self-start">
                  <EvidenceLens
                    number={selected ? citationNumber(run.draft, selected) : 0}
                    bullet={selected ? findBullet(run.draft, selected) : null}
                    check={selected ? checks.get(selected) : undefined}
                    profile={profile}
                    onClose={closeLens}
                  />
                </div>
              </div>
              <p className="text-[13px] text-[var(--muted)]">
                {run.writer_method === "llm"
                  ? `Rewritten for this job by AI in ${run.round} round${run.round === 1 ? "" : "s"}, then fact-checked.`
                  : "Built from your own bullet points. Add an AI key to have them rewritten for each job."}
              </p>
            </>
          ) : (
            !pending && (
              <div className="rounded-lg border border-dashed border-[var(--line-strong)] px-6 py-16 text-center">
                <p className="serif text-[1.25rem]">{streaming ? "Writing your draft…" : "No draft yet"}</p>
                <p className="mx-auto mt-2 max-w-[42ch] text-[14px] text-[var(--muted)]">
                  {streaming
                    ? "Follow the steps on the left. You'll be asked about anything the profile can't answer."
                    : "Write a tailored resume for this job. Every line will cite where it came from in your profile."}
                </p>
              </div>
            )
          )}

          <VersionPanel applicationId={id} refreshKey={`${run?.id}:${run?.status}`} />
        </div>
      </div>
    </div>
  );
}
