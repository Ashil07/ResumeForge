"use client";

import { useEffect, useState } from "react";

import { api } from "@/lib/api";
import type { GapQuestion, ProfileItem } from "@/lib/types";

interface Answer {
  yes: boolean;
  details: string;
  parent: string;
}

/** Gap questions: answered one at a time is calmer, but all fit on one screen here. */
export function GapForm({
  questions,
  disabled,
  onSubmit,
}: {
  questions: GapQuestion[];
  disabled: boolean;
  onSubmit: (answers: unknown[]) => void;
}) {
  const [answers, setAnswers] = useState<Record<string, Answer>>({});
  const [parents, setParents] = useState<ProfileItem[]>([]);

  useEffect(() => {
    api<{ items: ProfileItem[] }>("/profile")
      .then((p) => setParents(p.items.filter((i) => i.type === "project" || i.type === "experience")))
      .catch(() => setParents([]));
  }, []);

  const set = (rid: string, patch: Partial<Answer>) =>
    setAnswers((a) => {
      const current = a[rid] ?? { yes: false, details: "", parent: "" };
      return { ...a, [rid]: { ...current, ...patch } };
    });

  function submit() {
    onSubmit(
      questions.map((q) => {
        const a = answers[q.requirement_id];
        const yes = !!a?.yes && !!a.details.trim();
        return {
          requirement_id: q.requirement_id,
          name: q.name,
          has_experience: yes,
          details: yes ? a!.details.trim() : null,
          parent_id: yes && a!.parent ? a!.parent : null,
        };
      }),
    );
  }

  const answeredYes = questions.filter((q) => answers[q.requirement_id]?.yes).length;

  return (
    <section className="rounded-lg border border-[var(--warn)] bg-[var(--panel)] p-5 sm:p-6" aria-labelledby="gap-title">
      <h2 id="gap-title" className="h-section">
        Before writing, {questions.length === 1 ? "one question" : `${questions.length} questions`}
      </h2>
      <p className="mt-1.5 max-w-[60ch] text-[14.5px] text-[var(--muted)]">
        The job asks for these, and your profile doesn&apos;t mention them. Answer honestly: only what you confirm is added
        to your profile and used.
      </p>
      <ol className="mt-5 divide-y divide-[var(--line)]">
        {questions.map((q) => {
          const a = answers[q.requirement_id];
          return (
            <li key={q.requirement_id} className="py-4 first:pt-0">
              <fieldset>
                <legend className="text-[15px]">
                  {q.question}
                  {q.priority === "preferred" && <span className="ml-1.5 text-[13px] text-[var(--muted)]">(nice to have)</span>}
                </legend>
                <div className="mt-2.5 inline-flex rounded-md border border-[var(--line-strong)] p-0.5">
                  {(
                    [
                      [true, "Yes"],
                      [false, "No"],
                    ] as const
                  ).map(([val, label]) => (
                    <label
                      key={label}
                      className={`cursor-pointer rounded px-4 py-1.5 text-[14px] ${
                        !!a?.yes === val ? "bg-[var(--fg)] text-[var(--bg)]" : "text-[var(--muted)]"
                      }`}
                    >
                      <input
                        type="radio"
                        className="sr-only"
                        name={`gap-${q.requirement_id}`}
                        checked={!!a?.yes === val}
                        onChange={() => set(q.requirement_id, { yes: val })}
                      />
                      {label}
                    </label>
                  ))}
                </div>
                {a?.yes && (
                  <div className="mt-3 space-y-2.5">
                    <label className="block text-[13.5px] text-[var(--muted)]">
                      What did you do with {q.name}?
                      <textarea
                        className="input mt-1 min-h-20"
                        value={a.details}
                        onChange={(e) => set(q.requirement_id, { details: e.target.value })}
                      />
                    </label>
                    <label className="block text-[13.5px] text-[var(--muted)]">
                      Where should it go in your profile?
                      <select
                        className="input mt-1"
                        value={a.parent}
                        onChange={(e) => set(q.requirement_id, { parent: e.target.value })}
                      >
                        <option value="">As a skill, not tied to a project</option>
                        {parents.map((p) => (
                          <option key={p.id} value={p.id}>
                            Under {p.text}
                          </option>
                        ))}
                      </select>
                    </label>
                  </div>
                )}
              </fieldset>
            </li>
          );
        })}
      </ol>
      <div className="mt-2 flex flex-wrap items-center gap-3">
        <button className="btn" disabled={disabled} onClick={submit}>
          Continue to the draft
        </button>
        <span className="text-[13.5px] text-[var(--muted)]">
          {answeredYes ? `${answeredYes} will be added to your profile` : "Nothing will be added to your profile"}
        </span>
      </div>
    </section>
  );
}

export function ReviewForm({
  disabled,
  onSubmit,
}: {
  disabled: boolean;
  onSubmit: (review: { action: "approve" | "revise"; feedback?: string }) => void;
}) {
  const [feedback, setFeedback] = useState("");
  return (
    <section className="rounded-lg border border-[var(--accent)] bg-[var(--panel)] p-5 sm:p-6" aria-labelledby="review-title">
      <h2 id="review-title" className="h-section">
        Your review
      </h2>
      <p className="mt-1.5 text-[14.5px] text-[var(--muted)]">
        Approve to save this as a version you can download, or describe what to change.
      </p>
      <label className="mt-4 block text-[13.5px] text-[var(--muted)]">
        Changes (optional)
        <textarea
          className="input mt-1 min-h-20 text-[15px]"
          placeholder="For example: make it one page"
          value={feedback}
          onChange={(e) => setFeedback(e.target.value)}
        />
      </label>
      <div className="mt-3 flex flex-wrap gap-2">
        <button className="btn" disabled={disabled} onClick={() => onSubmit({ action: "approve" })}>
          Approve draft
        </button>
        <button
          className="btn-ghost"
          disabled={disabled || !feedback.trim()}
          onClick={() => onSubmit({ action: "revise", feedback })}
        >
          Request changes
        </button>
      </div>
    </section>
  );
}
