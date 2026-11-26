"use client";

import { useState } from "react";

import type { ItemType } from "@/lib/types";

export interface ItemInput {
  type: ItemType;
  parent_id?: string;
  text: string;
  skills: string[];
  start_date: string | null;
  end_date: string | null;
}

const DATED: ItemType[] = ["education", "experience", "project", "certification", "achievement", "hackathon"];

/** Small inline form for adding one profile item (or a bullet under a parent). */
export function ItemEditor({
  type,
  parentId,
  placeholder,
  onSave,
  onCancel,
}: {
  type: ItemType;
  parentId?: string;
  placeholder: string;
  onSave: (input: ItemInput) => Promise<void>;
  onCancel: () => void;
}) {
  const [text, setText] = useState("");
  const [skills, setSkills] = useState("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const dated = DATED.includes(type);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await onSave({
        type,
        parent_id: parentId,
        text: text.trim(),
        skills: type === "skill" ? [text.trim()] : skills.split(",").map((s) => s.trim()).filter(Boolean),
        start_date: start || null,
        end_date: end || null,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't save");
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="mt-2 space-y-2 rounded-md border border-[var(--line)] p-3">
      <input
        className="input text-sm"
        autoFocus
        required
        placeholder={placeholder}
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      {type !== "skill" && type !== "link" && (
        <input
          className="input text-sm"
          placeholder="Skills used, comma separated (optional)"
          value={skills}
          onChange={(e) => setSkills(e.target.value)}
        />
      )}
      {dated && (
        <div className="flex gap-2">
          <input
            className="input text-sm"
            placeholder="Start (YYYY or YYYY-MM)"
            pattern="\d{4}(-(0[1-9]|1[0-2]))?"
            value={start}
            onChange={(e) => setStart(e.target.value)}
          />
          <input
            className="input text-sm"
            placeholder="End (blank if ongoing)"
            pattern="\d{4}(-(0[1-9]|1[0-2]))?"
            value={end}
            onChange={(e) => setEnd(e.target.value)}
          />
        </div>
      )}
      {error && <p className="text-sm text-[var(--danger)]">{error}</p>}
      <div className="flex gap-2">
        <button className="btn text-sm" disabled={busy}>
          Add
        </button>
        <button type="button" className="btn-ghost text-sm" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </form>
  );
}
