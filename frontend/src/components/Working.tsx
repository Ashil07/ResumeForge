"use client";

import { useEffect, useState } from "react";

/** A small spinning ring. Static under reduced motion. */
export function Spinner({ size = 16, className = "" }: { size?: number; className?: string }) {
  return (
    <span
      aria-hidden
      className={`inline-block shrink-0 animate-spin rounded-full border-2 border-current border-r-transparent motion-reduce:animate-none ${className}`}
      style={{ width: size, height: size }}
    />
  );
}

/**
 * "We're working on it" panel for waits longer than a moment (AI calls, parsing).
 * Shows a sliding progress bar, the current phase, elapsed time, and after a while a
 * note that slow AI responses are normal. Announced politely to screen readers.
 *
 * Pass `detail` for a live message (e.g. the agent step that's running); otherwise the
 * panel steps through `phases` on a timer. Phases describe what genuinely happens, in
 * order, and stop on the last one rather than looping.
 */
export function Working({
  title,
  phases = [],
  detail,
  phaseMs = 4000,
  slowAfterS = 20,
  slowNote = "AI models can be slow at busy times. If one takes too long, ResumeForge falls back to its rule-based checks, so this will finish.",
  compact = false,
  className = "",
}: {
  title: string;
  phases?: string[];
  detail?: string | null;
  phaseMs?: number;
  slowAfterS?: number;
  slowNote?: string | null;
  compact?: boolean;
  className?: string;
}) {
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    const start = Date.now();
    const id = window.setInterval(() => setElapsed(Math.floor((Date.now() - start) / 1000)), 1000);
    return () => window.clearInterval(id);
  }, []);

  const phase = detail ?? (phases.length ? phases[Math.min(Math.floor((elapsed * 1000) / phaseMs), phases.length - 1)] : null);
  const time = elapsed >= 60 ? `${Math.floor(elapsed / 60)}m ${String(elapsed % 60).padStart(2, "0")}s` : `${elapsed}s`;

  return (
    <div
      role="status"
      aria-live="polite"
      className={`relative overflow-hidden rounded-lg border border-[var(--line)] bg-[var(--panel)] ${
        compact ? "px-4 py-3" : "px-5 py-4 sm:px-6 sm:py-5"
      } ${className}`}
    >
      <span className="progress-indeterminate" aria-hidden />
      <div className="flex items-start gap-3">
        <Spinner size={compact ? 14 : 16} className="mt-[3px] text-[var(--accent)]" />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-baseline justify-between gap-x-3">
            <p className={compact ? "text-[14px] font-medium" : "font-medium"}>{title}</p>
            {elapsed >= 3 && <p className="num text-[12.5px] text-[var(--faint)]">{time}</p>}
          </div>
          {phase && (
            <p key={phase} className="enter-fade mt-0.5 text-[13.5px] text-[var(--muted)]">
              {phase}
            </p>
          )}
          {slowNote && elapsed >= slowAfterS && <p className="mt-2 text-[13px] text-[var(--faint)]">{slowNote}</p>}
        </div>
      </div>
    </div>
  );
}

/** Inline page-loading line. */
export function Loading({ label = "Loading" }: { label?: string }) {
  return (
    <p role="status" className="flex items-center gap-2 text-[var(--muted)]">
      <Spinner size={14} />
      {label}…
    </p>
  );
}
