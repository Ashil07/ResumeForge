"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { api, download, json } from "@/lib/api";
import type { ApplicationStatus, ApplicationSummary, VersionSummary } from "@/lib/types";
import { useRequireAuth } from "@/lib/useRequireAuth";
import { Loading } from "@/components/Working";

const STATUSES: ApplicationStatus[] = ["draft", "applied", "interviewing", "offer", "rejected", "withdrawn"];

interface Row extends ApplicationSummary {
  versions: VersionSummary[];
}

export default function HistoryPage() {
  const ready = useRequireAuth();
  const [rows, setRows] = useState<Row[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!ready) return;
    (async () => {
      const apps = await api<ApplicationSummary[]>("/applications");
      const withVersions = await Promise.all(
        apps.map(async (a) => ({ ...a, versions: await api<VersionSummary[]>(`/applications/${a.id}/versions`) })),
      );
      setRows(withVersions);
    })().catch((e) => setError(e.message));
  }, [ready]);

  async function setStatus(id: string, status: ApplicationStatus) {
    setRows((r) => r && r.map((x) => (x.id === id ? { ...x, status } : x)));
    await api(`/applications/${id}`, { method: "PATCH", body: json({ status }) }).catch((e) => setError(e.message));
  }

  if (!ready) return null;
  return (
    <div className="space-y-6">
      <div>
        <h1 className="h-page">Application History</h1>
        <p className="mt-1 text-[var(--muted)]">
          Every job you&apos;ve tailored for, with the exact resume version you used. Your career profile is never
          changed by tailoring.
        </p>
      </div>
      {error && <p className="text-sm text-[var(--danger)]">{error}</p>}
      {!rows ? (
        <Loading label="Loading your applications" />
      ) : rows.length === 0 ? (
        <div className="card">
          <p>No applications yet.</p>
          <Link href="/jobs" className="btn mt-3 inline-block">
            Analyse a job description
          </Link>
        </div>
      ) : (
        <div className="card overflow-x-auto p-0">
          <table className="w-full text-sm">
            <thead className="text-left text-[var(--muted)]">
              <tr className="border-b border-[var(--line)]">
                <th className="p-3 font-medium">Application</th>
                <th className="p-3 font-medium">Fit</th>
                <th className="p-3 font-medium">Resume</th>
                <th className="p-3 font-medium">Status</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => {
                const latest = r.versions[0];
                const exported = r.versions.find((v) => v.exported_at);
                return (
                  <tr key={r.id} className="border-b border-[var(--line)] last:border-0">
                    <td className="p-3">
                      <Link href={`/studio/${r.id}`} className="font-medium hover:underline">
                        {r.role ?? "Untitled role"}
                      </Link>
                      <p className="text-[var(--muted)]">
                        {r.company ? `${r.company}, ` : ""}added {new Date(r.created_at).toLocaleDateString()}
                      </p>
                    </td>
                    <td className="p-3 tabular-nums">{r.fit_percent !== null ? `${r.fit_percent}%` : "—"}</td>
                    <td className="p-3">
                      {latest ? (
                        <div className="space-y-1">
                          <p>
                            v{latest.revision}
                            {latest.ats_total !== null && (
                              <span className="text-[var(--muted)]">, ATS estimate {latest.ats_total}</span>
                            )}
                          </p>
                          {exported && (
                            <button
                              className="text-[var(--accent)] underline"
                              onClick={() => download(`/versions/${exported.id}/files/pdf`).catch((e) => setError(e.message))}
                            >
                              PDF v{exported.revision}
                            </button>
                          )}
                        </div>
                      ) : (
                        <span className="text-[var(--muted)]">not generated</span>
                      )}
                    </td>
                    <td className="p-3">
                      <select
                        className="input w-auto"
                        value={r.status}
                        onChange={(e) => setStatus(r.id, e.target.value as ApplicationStatus)}
                        aria-label="Application status"
                      >
                        {STATUSES.map((s) => (
                          <option key={s} value={s}>
                            {s}
                          </option>
                        ))}
                      </select>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
