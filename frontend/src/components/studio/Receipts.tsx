"use client";

import { useState } from "react";

import type { ClaimCheck, DraftBullet } from "@/lib/types";

/** Fact-check receipts: what was checked, and what was cut for honesty. */
export function Receipts({
  checks,
  removed,
  llmJudge,
}: {
  checks: ClaimCheck[];
  removed: { bullet: DraftBullet; reason: string | null }[];
  llmJudge?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const removedIds = new Set(removed.map((r) => r.bullet.id));
  const shown = checks.filter((c) => !removedIds.has(c.bullet_id));
  const verified = shown.filter((c) => c.verdict === "supported").length;
  const partial = shown.filter((c) => c.verdict === "partially_supported").length;

  return (
    <div className="text-[14px]">
      <p className="flex flex-wrap items-center gap-x-4 gap-y-1">
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2 w-2 rounded-full bg-[var(--ok)]" aria-hidden />
          <span className="num">{verified}</span> verified
        </span>
        {partial > 0 && (
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-[var(--warn)]" aria-hidden />
            <span className="num">{partial}</span> partly supported
          </span>
        )}
        {removed.length > 0 ? (
          <button
            className="inline-flex items-center gap-1.5 underline decoration-[var(--line-strong)] underline-offset-[3px] hover:decoration-[var(--fg)]"
            aria-expanded={open}
            onClick={() => setOpen((o) => !o)}
          >
            <span className="h-2 w-2 rounded-full bg-[var(--danger)]" aria-hidden />
            <span className="num">{removed.length}</span> removed for honesty
          </button>
        ) : (
          <span className="text-[var(--muted)]">Nothing had to be removed</span>
        )}
        <span className="text-[13px] text-[var(--faint)]">
          {llmJudge ? "Checked by rules and an AI fact-checker" : "Checked by rules against your profile"}
        </span>
      </p>
      {open && removed.length > 0 && (
        <ul className="mt-3 space-y-3 border-l-2 border-[var(--danger)] pl-4">
          {removed.map((r) => (
            <li key={r.bullet.id}>
              <p className="serif struck text-[15px]">{r.bullet.text}</p>
              <p className="mt-0.5 text-[13.5px] text-[var(--muted)]">{r.reason ?? "Not supported by your profile."}</p>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
