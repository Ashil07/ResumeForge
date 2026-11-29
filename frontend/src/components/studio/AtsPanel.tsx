import type { RunView } from "@/lib/types";

/** The estimated ATS score with its six checks. Always called an estimate. */
export function AtsPanel({ ats }: { ats: NonNullable<RunView["ats"]> }) {
  return (
    <section aria-labelledby="ats-title">
      <div className="flex items-baseline justify-between gap-3">
        <h2 id="ats-title" className="text-[14.5px] font-medium">
          Estimated ATS fit
        </h2>
        <p className="serif num text-[2rem] leading-none font-medium">
          {ats.total}
          <span className="font-sans text-[13px] text-[var(--muted)]"> / 100</span>
        </p>
      </div>
      <ul className="mt-4 space-y-3 text-[13.5px]">
        {ats.checks.map((c) => (
          <li key={c.name}>
            <div className="flex justify-between gap-2">
              <span>{c.label}</span>
              <span className="num text-[var(--muted)]">
                {c.score === null ? "after export" : `${Math.round(c.score * 100)}%`}
              </span>
            </div>
            <div className="mt-1 h-1 rounded-full bg-[var(--line)]" aria-hidden>
              {c.score !== null && (
                <div className="h-1 rounded-full bg-[var(--fg)]" style={{ width: `${c.score * 100}%`, opacity: 0.75 }} />
              )}
            </div>
          </li>
        ))}
      </ul>
      {ats.fixes.length > 0 && (
        <div className="mt-5">
          <h3 className="text-[13.5px] font-medium">What would raise it</h3>
          <ul className="mt-1.5 list-disc space-y-1.5 pl-4 text-[13.5px] text-[var(--muted)]">
            {ats.fixes.slice(0, 5).map((f) => (
              <li key={f}>{f}</li>
            ))}
          </ul>
        </div>
      )}
      <p className="mt-4 text-[12.5px] text-[var(--faint)]">
        Based on what most applicant tracking systems check. No score guarantees a pass.
      </p>
    </section>
  );
}
