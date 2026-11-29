"use client";

import { useEffect } from "react";

import { DiffText } from "@/components/DiffText";
import { wordDiff } from "@/lib/diff";
import type { CareerProfile, ClaimCheck, DraftBullet } from "@/lib/types";

const VERDICT = {
  supported: { text: "Verified", color: "var(--ok)", body: "Every tool, number and title in this line appears in its evidence." },
  partially_supported: {
    text: "Partly supported",
    color: "var(--warn)",
    body: "Part of this line is in your profile, but not in the item it cites.",
  },
  unsupported: { text: "Not supported", color: "var(--danger)", body: "This line isn't backed by your profile." },
} as const;

/** Resolve an evidence ID to what the profile actually says. */
export function evidenceText(profile: CareerProfile | null, id: string): { where: string; text: string } | null {
  if (!profile) return null;
  if (id.startsWith("personal:")) {
    const field = id.slice("personal:".length) as keyof CareerProfile["personal"];
    const v = profile.personal[field];
    return typeof v === "string" ? { where: "Your headline", text: v } : null;
  }
  const item = profile.items.find((i) => i.id === id);
  if (!item) return null;
  const parent = item.parent_id ? profile.items.find((i) => i.id === item.parent_id) : null;
  const kind = item.type.replace("_bullet", "").replace("_", " ");
  const where = parent ? `${parent.text}, a bullet you wrote` : `Your ${kind}`;
  return { where, text: item.text };
}

/**
 * The evidence lens: the source behind one resume line, a word diff of your words
 * against the tailored wording, and the fact-check verdict.
 * A margin column on wide screens; a bottom sheet on phones.
 */
export function EvidenceLens({
  number,
  bullet,
  check,
  profile,
  onClose,
}: {
  number: number;
  bullet: DraftBullet | null;
  check?: ClaimCheck;
  profile: CareerProfile | null;
  onClose: () => void;
}) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  if (!bullet) {
    return (
      <aside className="hidden text-[13.5px] text-[var(--muted)] xl:block">
        <p>Select a citation number to see the evidence behind that line.</p>
      </aside>
    );
  }

  const verdict = VERDICT[check?.verdict ?? "supported"];
  const sources = bullet.evidence_ids.map((id) => ({ id, src: evidenceText(profile, id) }));
  const primary = sources.find((s) => s.src)?.src;

  return (
    <>
      <div className="fixed inset-0 z-40 bg-black/30 xl:hidden" onClick={onClose} aria-hidden />
      <aside
        role="dialog"
        aria-label={`Evidence for line ${number}`}
        className="fixed inset-x-0 bottom-0 z-50 max-h-[75vh] overflow-y-auto rounded-t-xl border-t border-[var(--line)] bg-[var(--panel)] px-5 pt-4 pb-8 xl:static xl:z-auto xl:max-h-none xl:overflow-visible xl:rounded-none xl:border-0 xl:bg-transparent xl:p-0"
      >
        <div className="mx-auto mb-3 h-1 w-10 rounded-full bg-[var(--line-strong)] xl:hidden" aria-hidden />
        <div className="flex items-start justify-between gap-3">
          <p className="text-[13px] text-[var(--muted)]">Line {number}</p>
          <button className="text-[13px] text-[var(--muted)] hover:text-[var(--fg)]" onClick={onClose}>
            Close
          </button>
        </div>

        <div className="mt-2 border-l-2 pl-3" style={{ borderColor: verdict.color }}>
          <p className="font-medium" style={{ color: verdict.color }}>
            {verdict.text}
          </p>
          <p className="mt-0.5 text-[13.5px] text-[var(--muted)]">{check?.reason ?? verdict.body}</p>
          {check && check.unsupported_spans.length > 0 && (
            <p className="mt-1 text-[13.5px]">
              Not in the cited evidence: <span className="font-medium">{check.unsupported_spans.join(", ")}</span>
            </p>
          )}
        </div>

        {primary && primary.text.trim() === bullet.text.trim() && (
          <div className="mt-5">
            <p className="text-[12.5px] text-[var(--muted)]">Used word for word from your profile</p>
            <p className="serif mt-1 text-[15px] leading-snug">{bullet.text}</p>
          </div>
        )}
        {primary && primary.text.trim() !== bullet.text.trim() && (
          <div className="mt-5 space-y-3">
            <div>
              <p className="text-[12.5px] text-[var(--muted)]">From your profile</p>
              <p className="serif mt-1 text-[15px] leading-snug">
                <DiffText segs={wordDiff(primary.text, bullet.text)} show="before" />
              </p>
            </div>
            <div>
              <p className="text-[12.5px] text-[var(--muted)]">On the resume</p>
              <p className="serif mt-1 text-[15px] leading-snug">
                <DiffText segs={wordDiff(primary.text, bullet.text)} show="after" />
              </p>
            </div>
            <p className="text-[12.5px] text-[var(--faint)]">
              Struck words were dropped; underlined words were added to match the job.
            </p>
          </div>
        )}

        <div className="mt-5">
          <p className="text-[12.5px] text-[var(--muted)]">
            Cited evidence ({sources.length})
          </p>
          <ul className="mt-1.5 space-y-2">
            {sources.map(({ id, src }) => (
              <li key={id} className="text-[13.5px]">
                <span className="block text-[var(--muted)]">{src?.where ?? "Not found in your current profile"}</span>
                {src && <span className="serif block text-[14.5px] leading-snug">{src.text}</span>}
                <code className="text-[11.5px] text-[var(--faint)]">{id}</code>
              </li>
            ))}
          </ul>
        </div>
      </aside>
    </>
  );
}
