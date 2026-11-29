"use client";

import type { ClaimCheck, DraftBullet, ResumeDraft } from "@/lib/types";

/** The tailored resume as a document. Each line ends in a citation; its colour is the
 *  fact-check verdict (ink = verified, ochre = partly supported). */
export function ResumeSheet({
  draft,
  checks,
  selected,
  onSelect,
}: {
  draft: ResumeDraft;
  checks: Map<string, ClaimCheck>;
  selected: string | null;
  onSelect: (bulletId: string) => void;
}) {
  // Number citations in reading order.
  const numbers = new Map<string, number>();
  const all = [draft.summary, ...draft.sections.flatMap((s) => s.entries.flatMap((e) => e.bullets))].filter(
    Boolean,
  ) as DraftBullet[];
  all.forEach((b, i) => numbers.set(b.id, i + 1));

  const Cite = ({ b }: { b: DraftBullet }) => (
    <button
      type="button"
      className="cite"
      data-verdict={checks.get(b.id)?.verdict ?? "supported"}
      aria-expanded={selected === b.id}
      aria-label={`Source ${numbers.get(b.id)}: show evidence`}
      onClick={() => onSelect(b.id)}
    >
      {numbers.get(b.id)}
    </button>
  );

  return (
    <article className="sheet" aria-label="Tailored resume">
      <header>
        <h2 className="text-[1.6rem] leading-tight font-medium tracking-tight">{draft.name ?? "Your name"}</h2>
        {draft.contact.length > 0 && (
          <p className="mt-1 font-sans text-[13px] break-words text-[var(--muted)]">{draft.contact.join("  |  ")}</p>
        )}
      </header>

      {draft.summary && (
        <section className="mt-5">
          <h3>Summary</h3>
          <p className={`mt-2 rounded-sm ${selected === draft.summary.id ? "bg-[var(--accent-soft)]" : ""}`}>
            {draft.summary.text}
            <Cite b={draft.summary} />
          </p>
        </section>
      )}

      {draft.skills.length > 0 && (
        <section className="mt-5">
          <h3>Skills</h3>
          <p className="mt-2">{draft.skills.join(", ")}</p>
        </section>
      )}

      {draft.sections.map((s) => (
        <section key={s.name} className="mt-5">
          <h3>{s.name}</h3>
          {s.entries.map((e) => (
            <div key={e.item_id} className="mt-2.5">
              <div className="flex flex-wrap items-baseline justify-between gap-x-3">
                <p className="font-semibold">{e.title}</p>
                {e.dates && <p className="text-[14px] text-[var(--muted)]">{e.dates}</p>}
              </div>
              {e.bullets.length > 0 && (
                <ul className="mt-1 space-y-1">
                  {e.bullets.map((b) => (
                    <li
                      key={b.id}
                      className={`-indent-4 rounded-sm pl-4 transition-colors ${
                        selected === b.id ? "bg-[var(--accent-soft)]" : ""
                      }`}
                    >
                      <span aria-hidden>• </span>
                      {b.text}
                      <Cite b={b} />
                    </li>
                  ))}
                </ul>
              )}
            </div>
          ))}
        </section>
      ))}
    </article>
  );
}

export function citationNumber(draft: ResumeDraft, bulletId: string): number {
  const all = [draft.summary, ...draft.sections.flatMap((s) => s.entries.flatMap((e) => e.bullets))].filter(
    Boolean,
  ) as DraftBullet[];
  return all.findIndex((b) => b.id === bulletId) + 1;
}

export function findBullet(draft: ResumeDraft, bulletId: string): DraftBullet | null {
  if (draft.summary?.id === bulletId) return draft.summary;
  for (const s of draft.sections) for (const e of s.entries) for (const b of e.bullets) if (b.id === bulletId) return b;
  return null;
}
