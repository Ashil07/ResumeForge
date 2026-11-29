"use client";

import { useState } from "react";

import { DiffText } from "@/components/DiffText";
import { wordDiff } from "@/lib/diff";

/** Hero specimen: a fragment of a tailored resume with working citations. */

interface Line {
  id: string;
  text: string;
  cite: number | null;
  verdict: "supported" | "partially_supported" | "removed";
  source?: { where: string; text: string };
  note: string;
}

const LINES: Line[] = [
  {
    id: "a",
    text: "Built a retrieval-augmented generation pipeline over 200+ course PDFs with LangChain and ChromaDB",
    cite: 1,
    verdict: "supported",
    source: {
      where: "Study Buddy project, your first bullet",
      text: "Built a RAG chatbot over 200+ course PDFs using LangChain and ChromaDB",
    },
    note: "Verified. Every tool and number appears in your own words; only the phrasing changed to match the job.",
  },
  {
    id: "b",
    text: "Served answers to 150 students through a FastAPI endpoint",
    cite: 2,
    verdict: "supported",
    source: {
      where: "Study Buddy project, your second bullet",
      text: "Wrote the FastAPI backend that served answers to 150 students in my batch",
    },
    note: "Verified. Rewritten to lead with the outcome.",
  },
  {
    id: "c",
    text: "Deployed the service on Kubernetes for high availability",
    cite: null,
    verdict: "removed",
    note: "Removed before you saw the draft. Kubernetes isn't anywhere in your profile, so the fact-checker cut the line.",
  },
];

export function CitationSpecimen() {
  const [active, setActive] = useState("a");
  const line = LINES.find((l) => l.id === active)!;

  return (
    <figure className="relative" aria-label="Example: a tailored resume where every line cites its source">
      <div className="sheet shadow-[0_1px_0_var(--line),0_24px_48px_-32px_rgba(27,34,48,0.35)]">
        <div className="flex flex-wrap items-baseline justify-between gap-x-4">
          <p className="text-[1.35rem] font-medium tracking-tight">Priya Sharma</p>
          <p className="font-sans text-[12.5px] text-[var(--muted)]">Tailored for AI Engineer Intern, Nimbus Labs</p>
        </div>
        <h3 className="mt-5">Projects</h3>
        <div className="mt-2 flex flex-wrap items-baseline justify-between gap-x-3">
          <p className="font-semibold">Study Buddy, a RAG assistant over course notes</p>
          <p className="text-[14px] text-[var(--muted)]">2025 – Present</p>
        </div>
        <ul className="mt-1.5 space-y-1.5">
          {LINES.map((l) =>
            l.verdict === "removed" ? (
              <li key={l.id} className="pl-4 -indent-4">
                <button
                  type="button"
                  className={`text-left ${active === l.id ? "rounded-sm bg-[var(--hl-miss)]" : ""}`}
                  onClick={() => setActive(l.id)}
                  aria-expanded={active === l.id}
                >
                  <span aria-hidden>• </span>
                  <span className="struck">{l.text}</span>
                  <span className="sr-only"> (removed: see why)</span>
                </button>
              </li>
            ) : (
              <li key={l.id} className="pl-4 -indent-4">
                <span aria-hidden>• </span>
                {l.text}
                <button
                  type="button"
                  className="cite"
                  data-verdict={l.verdict}
                  aria-expanded={active === l.id}
                  aria-label={`Source ${l.cite}`}
                  onClick={() => setActive(l.id)}
                >
                  {l.cite}
                </button>
              </li>
            ),
          )}
        </ul>
      </div>

      <figcaption
        aria-live="polite"
        className="mt-4 border-l-2 pl-4 text-[14px] sm:ml-10"
        style={{ borderColor: line.verdict === "removed" ? "var(--danger)" : "var(--ok)" }}
      >
        {line.source ? (
          <>
            <p className="text-[12.5px] text-[var(--muted)]">
              Source {line.cite}: {line.source.where}
            </p>
            <p className="serif mt-1 text-[15px] leading-snug">
              <DiffText segs={wordDiff(line.source.text, line.text)} show="before" />
            </p>
          </>
        ) : (
          <p className="text-[12.5px] text-[var(--muted)]">No source in your profile</p>
        )}
        <p className="mt-2 text-[var(--muted)]">{line.note}</p>
      </figcaption>
    </figure>
  );
}
