/**
 * Pure presentational, so it renders on the server (landing page) and client (Studio).
 *
 * The tailoring workflow as a vertical rail (docs/03-agent-workflow.md).
 * Live in Resume Studio (driven by SSE `node` events) and static on the landing page.
 * The four steps that can repeat sit inside a bracketed "revision loop".
 */

export type NodeState = "pending" | "active" | "done" | "paused";

export interface Step {
  id: string;
  label: string;
  hint: string;
}

const BEFORE_LOOP: Step[] = [
  { id: "jd_analyzer", label: "Read the job", hint: "Pulls out skills, qualifications and duties" },
  { id: "requirement_extractor", label: "Build the checklist", hint: "One weighted line per requirement" },
  { id: "evidence_retriever", label: "Search your profile", hint: "Finds proof for each requirement" },
  { id: "gap_analyzer", label: "Find the gaps", hint: "Matched, partial or missing" },
  { id: "ask_user_gaps", label: "Ask you", hint: "Only what you confirm is added" },
  { id: "resume_planner", label: "Plan the resume", hint: "Chooses what to include, and in what order" },
];
const LOOP: Step[] = [
  { id: "resume_writer", label: "Write", hint: "Every line cites its source" },
  { id: "critic", label: "Critique", hint: "Verbs, numbers, length" },
  { id: "fact_validator", label: "Fact-check", hint: "Each claim against your evidence" },
  { id: "ats_scorer", label: "Estimate ATS fit", hint: "Six checks, all explainable" },
];
const AFTER_LOOP: Step[] = [{ id: "human_review", label: "Your review", hint: "Approve, or ask for changes" }];

export const ORDER = [...BEFORE_LOOP, ...LOOP, ...AFTER_LOOP].map((s) => s.id);

export interface GraphEvent {
  node: string;
  summary: string;
}

/** Derive each step's state from the events seen so far. */
export function deriveStates(opts: {
  events: GraphEvent[];
  streaming: boolean;
  pending?: "gap_questions" | "review" | null;
  finished?: boolean;
}): Record<string, NodeState> {
  const { events, streaming, pending, finished } = opts;
  const states: Record<string, NodeState> = Object.fromEntries(ORDER.map((id) => [id, "pending"]));
  const seen = new Set(events.map((e) => e.node));

  // Anything before the furthest step reached is done (a resumed run doesn't replay events).
  let furthest = -1;
  for (const e of events) furthest = Math.max(furthest, ORDER.indexOf(e.node));
  if (pending === "review" || finished) furthest = Math.max(furthest, ORDER.indexOf("ats_scorer"));
  if (pending === "gap_questions") furthest = Math.max(furthest, ORDER.indexOf("gap_analyzer"));
  ORDER.forEach((id, i) => {
    if (i <= furthest || seen.has(id)) states[id] = "done";
  });
  if (pending === "gap_questions") states.ask_user_gaps = "paused";
  if (pending === "review") states.human_review = "paused";
  if (finished) states.human_review = "done";

  if (streaming && events.length) {
    const last = events[events.length - 1].node;
    const next =
      last === "ats_scorer" ? "human_review" : last === "human_review" ? "resume_planner" : ORDER[ORDER.indexOf(last) + 1];
    if (next && states[next] !== "paused") states[next] = "active";
  } else if (streaming) {
    states[ORDER[0]] = "active";
  }
  return states;
}

function Dot({ state }: { state: NodeState }) {
  if (state === "done") {
    return (
      <span className="relative z-10 flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded-full bg-[var(--fg)] text-[var(--bg)]">
        <svg width="10" height="10" viewBox="0 0 12 12" aria-hidden>
          <path d="M2.5 6.2 5 8.6 9.6 3.6" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </span>
    );
  }
  if (state === "active") {
    return (
      <span className="relative z-10 flex h-[18px] w-[18px] shrink-0 items-center justify-center">
        <span className="absolute inset-0 animate-ping rounded-full bg-[var(--accent)] opacity-30 motion-reduce:animate-none" />
        <span className="h-[18px] w-[18px] rounded-full border-2 border-[var(--accent)] bg-[var(--panel)]" />
      </span>
    );
  }
  if (state === "paused") {
    return (
      <span className="relative z-10 flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded-full border-2 border-[var(--warn)] bg-[var(--panel)]">
        <span className="h-2 w-2 rounded-full bg-[var(--warn)]" />
      </span>
    );
  }
  return <span className="relative z-10 h-[18px] w-[18px] shrink-0 rounded-full border border-[var(--line-strong)] bg-[var(--panel)]" />;
}

const STATE_TEXT: Record<NodeState, string> = {
  pending: "Not started",
  active: "Working",
  done: "Done",
  paused: "Waiting for you",
};

function Row({ step, state, summary, showHint }: { step: Step; state: NodeState; summary?: string; showHint: boolean }) {
  return (
    <li className="relative flex gap-3 pb-4 last:pb-0" aria-current={state === "active" ? "step" : undefined}>
      <Dot state={state} />
      <div className="-mt-0.5 min-w-0">
        <p
          className={`text-[14.5px] leading-snug ${
            state === "pending" ? "text-[var(--faint)]" : state === "paused" ? "font-medium text-[var(--warn)]" : "text-[var(--fg)]"
          } ${state === "active" ? "font-medium" : ""}`}
        >
          {step.label}
          <span className="sr-only">: {STATE_TEXT[state]}</span>
        </p>
        {summary ? (
          <p className="mt-0.5 text-[13px] leading-snug text-[var(--muted)]">{summary}</p>
        ) : showHint ? (
          <p className="mt-0.5 text-[13px] leading-snug text-[var(--faint)]">{step.hint}</p>
        ) : null}
      </div>
    </li>
  );
}

export function AgentGraph({
  states,
  events = [],
  round = 0,
  maxRounds = 3,
  showHints = false,
}: {
  states: Record<string, NodeState>;
  events?: GraphEvent[];
  round?: number;
  maxRounds?: number;
  showHints?: boolean;
}) {
  // The latest summary for each step (a looped step keeps its newest one).
  const summaries: Record<string, string> = {};
  for (const e of events) summaries[e.node] = e.summary;

  const rail = "absolute left-[8.5px] top-2 bottom-2 w-px bg-[var(--line-strong)]";
  return (
    <div className="relative">
      <ol className="relative" aria-label="Agent workflow">
        <span className={rail} aria-hidden />
        {BEFORE_LOOP.map((s) => (
          <Row key={s.id} step={s} state={states[s.id]} summary={summaries[s.id]} showHint={showHints} />
        ))}
        <li className="relative -ml-2 mb-4 rounded-md border border-dashed border-[var(--line-strong)] py-3 pr-3 pl-2">
          <div className="mb-3 flex items-center justify-between gap-2 pl-0.5 text-[12.5px] text-[var(--muted)]">
            <span className="inline-flex items-center gap-1.5">
              <svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" aria-hidden>
                <path d="M13 6.5A5 5 0 0 0 4.2 4.1M3 9.5A5 5 0 0 0 11.8 11.9" strokeLinecap="round" />
                <path d="M4.5 1.8 4 4.4l2.6.5M11.5 14.2l.5-2.6-2.6-.5" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              Revision loop
            </span>
            <span className="num">{round > 0 ? `Round ${round} of ${maxRounds}` : `Up to ${maxRounds} rounds`}</span>
          </div>
          <ol className="relative pl-2">
            <span className={rail.replace("left-[8.5px]", "left-[16.5px]")} aria-hidden />
            {LOOP.map((s) => (
              <Row key={s.id} step={s} state={states[s.id]} summary={summaries[s.id]} showHint={showHints} />
            ))}
          </ol>
        </li>
        {AFTER_LOOP.map((s) => (
          <Row key={s.id} step={s} state={states[s.id]} summary={summaries[s.id]} showHint={showHints} />
        ))}
      </ol>
    </div>
  );
}
