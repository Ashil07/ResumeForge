"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { ImportPanel } from "@/components/ImportPanel";
import { ItemEditor, type ItemInput } from "@/components/ItemEditor";
import { api, auth, json } from "@/lib/api";
import type { CareerProfile, ItemType, PersonalInfo, ProfileItem } from "@/lib/types";
import { SECTIONS } from "@/lib/types";
import { useRequireAuth } from "@/lib/useRequireAuth";
import { Loading } from "@/components/Working";

const PLACEHOLDER: Partial<Record<ItemType, string>> = {
  education: "B.Tech Computer Science — NMAM Institute of Technology",
  skill: "Python",
  experience: "AI Intern — Acme Analytics",
  experience_bullet: "What you did, with a number if you have one",
  project: "Study Buddy — RAG assistant over course notes",
  project_bullet: "Built … using … which resulted in …",
  certification: "AWS Certified Cloud Practitioner",
  achievement: "Winner, Smart India Hackathon 2024",
  hackathon: "Smart India Hackathon — built an X for Y",
  link: "https://your-portfolio.dev",
};

export default function ProfilePage() {
  const ready = useRequireAuth();
  const [profile, setProfile] = useState<CareerProfile | null>(null);
  const [error, setError] = useState<string | null>(null);
  // "type" for a top-level add, or "bullet:<parentId>" for a bullet add.
  const [adding, setAdding] = useState<string | null>(null);

  const load = useCallback(() => {
    api<CareerProfile>("/profile").then(setProfile).catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    if (ready) load();
  }, [ready, load]);

  async function addItem(input: ItemInput) {
    await api<ProfileItem>("/profile/items", { method: "POST", body: json(input) });
    setAdding(null);
    load();
  }

  async function deleteItem(item: ProfileItem) {
    const hasBullets = profile?.items.some((i) => i.parent_id === item.id);
    if (hasBullets && !confirm("Delete this item and all its bullet points?")) return;
    await api(`/profile/items/${encodeURIComponent(item.id)}`, { method: "DELETE" });
    load();
  }

  if (!ready) return null;
  if (error) return <p className="text-[var(--danger)]">Couldn&apos;t load your profile: {error}</p>;
  if (!profile) return <Loading label="Loading your profile" />;

  const bulletsOf = (id: string) => profile.items.filter((i) => i.parent_id === id);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="h-page">My Career Profile</h1>
        <p className="mt-1 text-[var(--muted)]">
          Your single source of truth. Tailored resumes only ever use what&apos;s here.
        </p>
      </div>

      <ImportPanel onImported={setProfile} />
      <PersonalForm initial={profile.personal} onSaved={load} />

      {SECTIONS.map((section) => {
        const items = profile.items.filter((i) => i.type === section.type);
        return (
          <section key={section.type} className="card">
            <div className="flex items-center justify-between">
              <h2 className="h-section">{section.label}</h2>
              <button className="btn-ghost text-sm" onClick={() => setAdding(section.type)}>
                + Add
              </button>
            </div>

            {section.type === "skill" ? (
              <div className="mt-3 flex flex-wrap gap-2">
                {items.map((s) => (
                  <span
                    key={s.id}
                    className="group flex items-center gap-1 rounded-full border border-[var(--line)] px-3 py-1 text-sm"
                  >
                    {s.text}
                    <button
                      className="text-[var(--muted)] hover:text-[var(--danger)]"
                      onClick={() => deleteItem(s)}
                      aria-label={`Remove ${s.text}`}
                    >
                      ✕
                    </button>
                  </span>
                ))}
              </div>
            ) : (
              <ul className="mt-3 space-y-3">
                {items.map((item) => (
                  <li key={item.id}>
                    <ItemRow item={item} onDelete={deleteItem} />
                    {section.bullet && (
                      <div className="ml-5 mt-1">
                        <ul className="list-disc space-y-1 pl-4 text-sm">
                          {bulletsOf(item.id).map((b) => (
                            <li key={b.id}>
                              <ItemRow item={b} onDelete={deleteItem} />
                            </li>
                          ))}
                        </ul>
                        {adding === `bullet:${item.id}` ? (
                          <ItemEditor
                            type={section.bullet}
                            parentId={item.id}
                            placeholder={PLACEHOLDER[section.bullet] ?? ""}
                            onSave={addItem}
                            onCancel={() => setAdding(null)}
                          />
                        ) : (
                          <button
                            className="mt-1 text-sm text-[var(--accent)]"
                            onClick={() => setAdding(`bullet:${item.id}`)}
                          >
                            + bullet point
                          </button>
                        )}
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            )}

            {items.length === 0 && adding !== section.type && (
              <p className="mt-2 text-sm text-[var(--muted)]">Nothing here yet.</p>
            )}
            {adding === section.type && (
              <ItemEditor
                type={section.type}
                placeholder={PLACEHOLDER[section.type] ?? ""}
                onSave={addItem}
                onCancel={() => setAdding(null)}
              />
            )}
          </section>
        );
      })}

      <DangerZone />
    </div>
  );
}

function DangerZone() {
  const router = useRouter();
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  async function remove() {
    if (!confirm("Permanently delete your account, profile, applications and resumes? This cannot be undone.")) return;
    try {
      await api("/auth/me/delete", { method: "POST", body: json({ password }) });
      auth.clear();
      router.replace("/register");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn't delete the account");
    }
  }
  return (
    <section className="card border-[var(--danger)]">
      <h2 className="font-medium text-[var(--danger)]">Delete account</h2>
      <p className="mt-1 text-sm text-[var(--muted)]">
        Removes your profile, embeddings, applications, generation runs and every resume version.
      </p>
      <div className="mt-3 flex flex-wrap gap-2">
        <input
          className="input max-w-xs"
          type="password"
          placeholder="Confirm with your password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        <button className="btn-ghost text-[var(--danger)]" disabled={!password} onClick={remove}>
          Delete everything
        </button>
      </div>
      {error && <p className="mt-2 text-sm text-[var(--danger)]">{error}</p>}
    </section>
  );
}

function ItemRow({ item, onDelete }: { item: ProfileItem; onDelete: (i: ProfileItem) => void }) {
  const dates = [item.start_date, item.data.current ? "present" : item.end_date].filter(Boolean).join(" – ");
  return (
    <div className="group flex items-start gap-3">
      <div className="flex-1">
        <span>{item.text}</span>
        {dates && <span className="ml-2 text-sm text-[var(--muted)]">{dates}</span>}
        {item.skills.length > 0 && item.type !== "skill" && (
          <span className="ml-2 text-xs text-[var(--muted)]">{item.skills.join(", ")}</span>
        )}
      </div>
      <code className="hidden text-xs text-[var(--muted)] sm:inline" title="Evidence ID">
        {item.id}
      </code>
      <button
        className="text-sm text-[var(--muted)] hover:text-[var(--danger)]"
        onClick={() => onDelete(item)}
        aria-label="Delete"
      >
        ✕
      </button>
    </div>
  );
}

function PersonalForm({ initial, onSaved }: { initial: PersonalInfo; onSaved: () => void }) {
  const [form, setForm] = useState(initial);
  const [status, setStatus] = useState<string | null>(null);
  const fields: [keyof PersonalInfo, string][] = [
    ["name", "Full name"],
    ["email", "Email"],
    ["phone", "Phone"],
    ["location", "Location"],
    ["headline", "Headline"],
  ];

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setStatus("Saving…");
    try {
      await api("/profile/personal", { method: "PUT", body: json(form) });
      setStatus("Saved");
      onSaved();
    } catch (err) {
      setStatus(err instanceof Error ? err.message : "Couldn't save");
    }
  }

  return (
    <form onSubmit={save} className="card">
      <h2 className="h-section">Personal details</h2>
      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        {fields.map(([key, label]) => (
          <label key={key} className={`block text-sm ${key === "headline" ? "sm:col-span-2" : ""}`}>
            {label}
            <input
              className="input mt-1"
              value={(form[key] as string | null) ?? ""}
              onChange={(e) => setForm({ ...form, [key]: e.target.value || null })}
            />
          </label>
        ))}
      </div>
      {form.links.length > 0 && (
        <p className="mt-3 text-sm text-[var(--muted)]">
          Links: {form.links.map((l) => `${l.label} (${l.url})`).join(", ")}
        </p>
      )}
      <div className="mt-4 flex items-center gap-3">
        <button className="btn text-sm">Save details</button>
        {status && <span className="text-sm text-[var(--muted)]">{status}</span>}
      </div>
    </form>
  );
}
