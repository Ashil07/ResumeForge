"use client";

import { useState } from "react";

import { api, json } from "@/lib/api";
import { IMPORT_PHASES } from "@/lib/phases";
import { Working } from "./Working";
import type { CareerProfile, DraftItem, ProfileDraft } from "@/lib/types";
import { SECTIONS } from "@/lib/types";

/**
 * Upload a resume, review the parsed draft, then confirm.
 * Nothing is saved until the user confirms (docs/components/resume-parser.md).
 */
export function ImportPanel({ onImported }: { onImported: (p: CareerProfile) => void }) {
  const [draft, setDraft] = useState<ProfileDraft | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function upload(file: File) {
    setBusy(true);
    setError(null);
    try {
      const form = new FormData();
      form.append("file", file);
      setDraft(await api<ProfileDraft>("/profile/import", { method: "POST", body: form }));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setBusy(false);
    }
  }

  function update(tempId: string, text: string) {
    setDraft((d) => d && { ...d, items: d.items.map((i) => (i.temp_id === tempId ? { ...i, text } : i)) });
  }

  function remove(tempId: string) {
    // Removing a parent also removes its bullets.
    setDraft(
      (d) =>
        d && {
          ...d,
          items: d.items.filter((i) => i.temp_id !== tempId && i.parent_temp_id !== tempId),
        },
    );
  }

  async function confirm() {
    if (!draft) return;
    setBusy(true);
    setError(null);
    try {
      const profile = await api<CareerProfile>("/profile/import/confirm", {
        method: "POST",
        body: json(draft),
      });
      setDraft(null);
      onImported(profile);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Import failed");
    } finally {
      setBusy(false);
    }
  }

  if (!draft) {
    return (
      <div className="card">
        <h2 className="h-section">Import an existing resume</h2>
        <p className="mt-1 text-sm text-[var(--muted)]">
          PDF or DOCX, up to 5 MB. You&apos;ll review everything before it&apos;s saved.
        </p>
        <input
          type="file"
          accept=".pdf,.docx"
          disabled={busy}
          className="mt-3 text-sm"
          onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])}
        />
        {busy && <Working title="Reading your resume" phases={IMPORT_PHASES} phaseMs={2500} slowNote={null} compact className="mt-4" />}
        {error && <p className="mt-2 text-sm text-[var(--danger)]">{error}</p>}
      </div>
    );
  }

  const children = (id: string) => draft.items.filter((i) => i.parent_temp_id === id);
  return (
    <div className="card space-y-4">
      <div>
        <h2 className="h-section">Review your imported profile</h2>
        <p className="text-sm text-[var(--muted)]">
          Fix anything the parser got wrong and remove what you don&apos;t want. Only confirmed
          items become evidence.
        </p>
      </div>
      {draft.warnings.map((w) => (
        <p key={w} className="text-sm text-[var(--warn)]">
          ⚠ {w}
        </p>
      ))}
      <p className="text-sm">
        <span className="text-[var(--muted)]">Detected: </span>
        {[draft.personal.name, draft.personal.email, draft.personal.phone].filter(Boolean).join(", ") ||
          "no contact details"}
      </p>

      {SECTIONS.map((section) => {
        const items = draft.items.filter((i) => i.type === section.type);
        if (!items.length) return null;
        return (
          <div key={section.type}>
            <h3 className="text-sm font-medium text-[var(--muted)]">{section.label}</h3>
            <ul className="mt-1 space-y-2">
              {items.map((item) => (
                <li key={item.temp_id}>
                  <DraftRow item={item} onChange={update} onRemove={remove} />
                  <ul className="ml-6 mt-1 space-y-1">
                    {children(item.temp_id).map((b) => (
                      <li key={b.temp_id}>
                        <DraftRow item={b} onChange={update} onRemove={remove} />
                      </li>
                    ))}
                  </ul>
                </li>
              ))}
            </ul>
          </div>
        );
      })}

      {error && <p className="text-sm text-[var(--danger)]">{error}</p>}
      <div className="flex gap-2">
        <button className="btn" disabled={busy || !draft.items.length} onClick={confirm}>
          Save {draft.items.length} items to my profile
        </button>
        <button className="btn-ghost" disabled={busy} onClick={() => setDraft(null)}>
          Discard
        </button>
      </div>
    </div>
  );
}

function DraftRow({
  item,
  onChange,
  onRemove,
}: {
  item: DraftItem;
  onChange: (id: string, text: string) => void;
  onRemove: (id: string) => void;
}) {
  const dates = [item.start_date, item.data.current ? "present" : item.end_date].filter(Boolean).join(" – ");
  return (
    <div className="flex items-start gap-2">
      <input
        className="input text-sm"
        value={item.text}
        onChange={(e) => onChange(item.temp_id, e.target.value)}
        aria-label={`${item.type} text`}
      />
      {dates && <span className="whitespace-nowrap pt-2 text-xs text-[var(--muted)]">{dates}</span>}
      <button
        className="pt-1.5 text-sm text-[var(--muted)] hover:text-[var(--danger)]"
        onClick={() => onRemove(item.temp_id)}
        aria-label="Remove"
      >
        ✕
      </button>
    </div>
  );
}
