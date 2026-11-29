"use client";

import { useEffect, useRef, useState } from "react";

import { api, download } from "@/lib/api";
import { Spinner } from "@/components/Working";
import type { Version, VersionSummary } from "@/lib/types";

/**
 * Download the latest saved version as PDF or Word. Exports it first if needed
 * (export also runs the parseability check and freezes that version).
 */
export function DownloadMenu({ applicationId, refreshKey }: { applicationId: string; refreshKey: string }) {
  const [latest, setLatest] = useState<VersionSummary | null>(null);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api<VersionSummary[]>(`/applications/${applicationId}/versions`)
      .then((v) => setLatest(v[0] ?? null))
      .catch(() => setLatest(null));
  }, [applicationId, refreshKey]);

  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent) => !ref.current?.contains(e.target as Node) && setOpen(false);
    const esc = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", esc);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", esc);
    };
  }, [open]);

  async function get(fmt: "pdf" | "docx") {
    if (!latest) return;
    setBusy(fmt);
    setError(null);
    try {
      if (!latest.exported_at) {
        const v = await api<Version>(`/versions/${latest.id}/export`, { method: "POST" });
        setLatest(v);
      }
      await download(`/versions/${latest.id}/files/${fmt}`);
      setOpen(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Download failed");
    } finally {
      setBusy(null);
    }
  }

  if (!latest) {
    return (
      <button className="btn-ghost" disabled title="Approve a draft to download it">
        Download
      </button>
    );
  }

  return (
    <div className="relative" ref={ref}>
      <button className="btn-ghost" aria-haspopup="menu" aria-expanded={open} onClick={() => setOpen((o) => !o)}>
        Download
        <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden>
          <path d="M3 4.5 6 7.5 9 4.5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
        </svg>
      </button>
      {open && (
        <div
          role="menu"
          className="absolute right-0 z-30 mt-2 w-64 rounded-lg border border-[var(--line)] bg-[var(--panel)] p-1.5 shadow-[0_12px_32px_-16px_rgba(0,0,0,0.35)]"
        >
          <p className="px-2.5 pt-1.5 pb-2 text-[12.5px] text-[var(--muted)]">
            Version {latest.revision}
            {latest.exported_at ? ", exported" : ". Downloading exports and locks it."}
          </p>
          {(
            [
              ["pdf", "PDF", "Best for applying online"],
              ["docx", "Word document", "If a form asks for .docx"],
            ] as const
          ).map(([fmt, label, hint]) => (
            <button
              key={fmt}
              role="menuitem"
              className="flex w-full flex-col items-start rounded-md px-2.5 py-2 text-left hover:bg-[var(--accent-soft)] disabled:opacity-60"
              disabled={!!busy}
              onClick={() => get(fmt)}
            >
              <span className="flex items-center gap-2 font-medium">
                {busy === fmt && <Spinner size={13} className="text-[var(--accent)]" />}
                {busy === fmt ? (latest.exported_at ? "Downloading…" : "Exporting and checking…") : label}
              </span>
              <span className="text-[12.5px] text-[var(--muted)]">{hint}</span>
            </button>
          ))}
          {error && <p className="px-2.5 pb-1.5 text-[13px] text-[var(--danger)]">{error}</p>}
        </div>
      )}
    </div>
  );
}
