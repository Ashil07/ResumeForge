"use client";

import { useMemo, useState } from "react";

import type { GapLabel } from "@/lib/types";

export interface Span {
  start: number;
  end: number;
  requirement_id: string;
}

export interface MarkInfo {
  name: string;
  label: GapLabel;
  priority: "required" | "preferred";
  evidence?: { snippet: string; evidence_id: string }[];
  question?: string | null;
}

const LABEL_TEXT: Record<GapLabel, string> = {
  matched: "Covered by your profile",
  partial: "Partly covered",
  missing: "Not in your profile",
};

/**
 * The job description with every requirement marked in place, like a highlighter
 * on paper: green = covered, amber = partly covered, wavy red underline = missing.
 * Click or tap a mark to see why.
 */
export function JdHighlight({
  text,
  spans,
  info,
  maxHeight,
  staggerMs = 0,
}: {
  text: string;
  spans: Span[];
  info: Record<string, MarkInfo>;
  maxHeight?: string;
  /** Delay step between marks, for the landing page's highlighter sweep. */
  staggerMs?: number;
}) {
  const [selected, setSelected] = useState<{ rid: string; key: number } | null>(null);

  const pieces = useMemo(() => {
    const out: ({ kind: "text"; text: string } | { kind: "mark"; text: string; rid: string; key: number })[] = [];
    let pos = 0;
    spans
      .filter((s) => info[s.requirement_id])
      .forEach((s, n) => {
        if (s.start > pos) out.push({ kind: "text", text: text.slice(pos, s.start) });
        out.push({ kind: "mark", text: text.slice(s.start, s.end), rid: s.requirement_id, key: n });
        pos = s.end;
      });
    if (pos < text.length) out.push({ kind: "text", text: text.slice(pos) });
    return out;
  }, [text, spans, info]);

  const sel = selected ? info[selected.rid] : null;

  return (
    <div>
      <Legend />
      <div className="mt-4 grid gap-5 lg:grid-cols-[minmax(0,1fr)_17rem]">
        <div
          className="serif overflow-y-auto whitespace-pre-wrap text-[15.5px] leading-[1.7] text-[var(--fg)]"
          style={maxHeight ? { maxHeight } : undefined}
        >
          {pieces.map((p, i) =>
            p.kind === "text" ? (
              <span key={i}>{p.text}</span>
            ) : (
              <mark
                key={i}
                className="hl"
                data-label={info[p.rid].label}
                role="button"
                tabIndex={0}
                aria-pressed={selected?.key === p.key}
                aria-label={`${p.text}: ${LABEL_TEXT[info[p.rid].label]}`}
                onClick={() => setSelected({ rid: p.rid, key: p.key })}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    setSelected({ rid: p.rid, key: p.key });
                  }
                }}
                style={
                  {
                    "--d": `${p.key * staggerMs}ms`,
                    ...(selected?.key === p.key ? { outline: "1.5px solid var(--fg)", outlineOffset: 1 } : {}),
                  } as React.CSSProperties
                }
              >
                {p.text}
              </mark>
            ),
          )}
        </div>
        <aside aria-live="polite" className="lg:sticky lg:top-20 lg:self-start">
          {sel ? (
            <div className="border-l-2 pl-4" style={{ borderColor: `var(--${sel.label === "matched" ? "ok" : sel.label === "partial" ? "warn" : "danger"})` }}>
              <p className="font-medium">{sel.name}</p>
              <p className="text-[13px] text-[var(--muted)]">
                {LABEL_TEXT[sel.label]}, {sel.priority}
              </p>
              {sel.evidence && sel.evidence.length > 0 && (
                <div className="mt-3 space-y-2">
                  {sel.evidence.slice(0, 2).map((e) => (
                    <p key={e.evidence_id} className="serif text-[14px] leading-snug">
                      {e.snippet}
                    </p>
                  ))}
                </div>
              )}
              {sel.question && <p className="mt-3 text-[13.5px] text-[var(--muted)]">{sel.question}</p>}
            </div>
          ) : (
            <p className="text-[13.5px] text-[var(--muted)]">Select a marked phrase to see the evidence behind it.</p>
          )}
        </aside>
      </div>
    </div>
  );
}

export function Legend() {
  return (
    <ul className="flex flex-wrap gap-x-5 gap-y-1.5 text-[13px] text-[var(--muted)]">
      <li className="flex items-center gap-2">
        <mark className="hl" data-label="matched">
          covered
        </mark>
        by your profile
      </li>
      <li className="flex items-center gap-2">
        <mark className="hl" data-label="partial">
          partly
        </mark>
        covered
      </li>
      <li className="flex items-center gap-2">
        <mark className="hl" data-label="missing">
          missing
        </mark>
        from your profile
      </li>
    </ul>
  );
}

/** Find spans for a fixed list of phrases (used by the landing-page demo). */
export function spansFor(text: string, phrases: { phrase: string; id: string }[]): Span[] {
  const out: Span[] = [];
  for (const { phrase, id } of phrases) {
    const i = text.toLowerCase().indexOf(phrase.toLowerCase());
    if (i >= 0) out.push({ start: i, end: i + phrase.length, requirement_id: id });
  }
  return out.sort((a, b) => a.start - b.start);
}
