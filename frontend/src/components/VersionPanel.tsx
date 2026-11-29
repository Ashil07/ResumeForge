"use client";

import { useCallback, useEffect, useState } from "react";

import { api, download, json } from "@/lib/api";
import { Spinner } from "./Working";
import type { ClaimCheck, DraftBullet, Version, VersionDiff, VersionSummary } from "@/lib/types";

/**
 * Saved versions of the tailored resume for one application: pick a revision,
 * edit bullets (each save = new revision), see the diff, export and download.
 */
export function VersionPanel({ applicationId, refreshKey }: { applicationId: string; refreshKey: string }) {
  const [versions, setVersions] = useState<VersionSummary[]>([]);
  const [current, setCurrent] = useState<Version | null>(null);
  const [diff, setDiff] = useState<VersionDiff | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const open = useCallback(async (id: string) => {
    const v = await api<Version>(`/versions/${id}`);
    setCurrent(v);
    setDiff(
      v.parent_version_id
        ? await api<VersionDiff>(`/versions/${id}/diff?against=${v.parent_version_id}`)
        : null,
    );
  }, []);

  const load = useCallback(async () => {
    const list = await api<VersionSummary[]>(`/applications/${applicationId}/versions`);
    setVersions(list);
    if (list[0]) await open(list[0].id);
  }, [applicationId, open]);

  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, [load, refreshKey]);

  async function act(fn: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await fn();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  async function saveEdit(bulletId: string, text: string | null) {
    await act(async () => {
      const edit = text === null ? { bullet_id: bulletId, delete: true } : { bullet_id: bulletId, text };
      const v = await api<Version>(`/versions/${current!.id}/edit`, {
        method: "POST",
        body: json({ edits: [edit] }),
      });
      setVersions(await api<VersionSummary[]>(`/applications/${applicationId}/versions`));
      await open(v.id);
    });
  }

  if (!versions.length) return null;
  const checks = new Map((current?.validation?.checks ?? []).map((c) => [c.bullet_id, c]));
  const exported = !!current?.exported_at;
  const parse = current?.ats?.checks.find((c) => c.name === "parseability");

  return (
    <section className="card space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="h-section">Saved versions</h2>
        <select
          className="input ml-auto w-auto text-sm"
          value={current?.id ?? ""}
          onChange={(e) => act(() => open(e.target.value))}
        >
          {versions.map((v) => (
            <option key={v.id} value={v.id}>
              Version {v.revision}, {v.origin === "user_edit" ? "your edit" : "approved draft"}
              {v.exported_at ? ", exported" : ""}
              {v.ats_total !== null ? ` (ATS ${v.ats_total})` : ""}
            </option>
          ))}
        </select>
      </div>

      {current && (
        <>
          {current.profile_changed_since && (
            <p className="text-sm text-[var(--warn)]">
              ⚠ Your profile changed after this version was made. Start a new run to use the latest facts.
            </p>
          )}
          {diff && diff.bullets.length > 0 && (
            <details className="text-sm">
              <summary className="cursor-pointer text-[var(--muted)]">
                {diff.bullets.length} change(s) since v{diff.from_revision}
              </summary>
              <ul className="mt-2 space-y-1">
                {diff.bullets.map((d) => (
                  <li key={d.bullet_id}>
                    {d.before && <s className="text-[var(--muted)]">{d.before}</s>}
                    {d.before && d.after && <span className="text-[var(--faint)]"> became </span>}
                    {d.after && <span>{d.after}</span>}
                  </li>
                ))}
              </ul>
            </details>
          )}

          <div className="space-y-3 border-t border-[var(--line)] pt-3">
            {current.draft.sections.map((s) => (
              <div key={s.name}>
                <h3 className="serif text-[15px] font-semibold">{s.name}</h3>
                {s.entries.map((e) => (
                  <div key={e.item_id} className="mt-1">
                    <p className="text-sm font-medium">{e.title}</p>
                    <ul className="space-y-1">
                      {e.bullets.map((b) => (
                        <EditableBullet
                          key={b.id}
                          bullet={b}
                          check={checks.get(b.id)}
                          locked={exported || busy}
                          onSave={(text) => saveEdit(b.id, text)}
                        />
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            ))}
          </div>

          {error && <p className="text-sm text-[var(--danger)]">{error}</p>}
          <div className="flex flex-wrap items-center gap-2 border-t border-[var(--line)] pt-3">
            {!exported ? (
              <button
                className="btn text-sm"
                disabled={busy}
                onClick={() =>
                  act(async () => {
                    setCurrent(await api<Version>(`/versions/${current.id}/export`, { method: "POST" }));
                    setVersions(await api<VersionSummary[]>(`/applications/${applicationId}/versions`));
                  })
                }
              >
                {busy ? (
                  <>
                    <Spinner size={14} /> Exporting and checking…
                  </>
                ) : (
                  "Export PDF & DOCX"
                )}
              </button>
            ) : (
              <>
                <button className="btn text-sm" onClick={() => act(() => download(`/versions/${current.id}/files/pdf`))}>
                  Download PDF
                </button>
                <button className="btn-ghost text-sm" onClick={() => act(() => download(`/versions/${current.id}/files/docx`))}>
                  Download DOCX
                </button>
              </>
            )}
            {parse?.score !== null && parse?.score !== undefined && (
              <span className="text-sm text-[var(--muted)]">
                Parseability {Math.round(parse.score * 100)}%, ATS estimate {current.ats?.total}
              </span>
            )}
          </div>
          {exported && (
            <p className="text-xs text-[var(--muted)]">Exported versions are frozen. Editing one creates a new revision.</p>
          )}
        </>
      )}
    </section>
  );
}

function EditableBullet({
  bullet,
  check,
  locked,
  onSave,
}: {
  bullet: DraftBullet;
  check?: ClaimCheck;
  locked: boolean;
  onSave: (text: string | null) => void;
}) {
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState(bullet.text);
  const flag =
    check?.verdict === "unsupported"
      ? { cls: "text-[var(--danger)]", label: "not in your profile" }
      : check?.verdict === "partially_supported"
        ? { cls: "text-[var(--warn)]", label: "partly supported" }
        : null;

  if (editing) {
    return (
      <li className="space-y-1">
        <textarea className="input text-sm" value={text} onChange={(e) => setText(e.target.value)} />
        <div className="flex gap-2 text-sm">
          <button className="btn text-sm" disabled={!text.trim()} onClick={() => { setEditing(false); onSave(text.trim()); }}>
            Save as new revision
          </button>
          <button className="btn-ghost text-sm" onClick={() => { setEditing(false); setText(bullet.text); }}>
            Cancel
          </button>
          <button className="ml-auto text-[var(--danger)]" onClick={() => { setEditing(false); onSave(null); }}>
            Delete bullet
          </button>
        </div>
      </li>
    );
  }
  return (
    <li className="group text-sm">
      • {bullet.text}
      {bullet.origin === "user_edit" && <span className="ml-1 text-xs text-[var(--muted)]">(edited)</span>}
      {flag && (
        <span className={`ml-2 text-xs ${flag.cls}`} title={check?.reason ?? ""}>
          ⚠ {flag.label}
        </span>
      )}
      {!locked && (
        <button className="ml-2 hidden text-xs text-[var(--accent)] group-hover:inline" onClick={() => setEditing(true)}>
          edit
        </button>
      )}
    </li>
  );
}
