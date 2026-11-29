import type { Seg } from "@/lib/diff";

/**
 * Render a word diff.
 *  show="before": the source text, with words the tailored line dropped struck through.
 *  show="after":  the tailored line, with words it added underlined.
 *  show="both":   one inline view of both.
 */
export function DiffText({ segs, show = "both" }: { segs: Seg[]; show?: "before" | "after" | "both" }) {
  return (
    <>
      {segs.map((s, i) => {
        if (s.kind === "same") return <span key={i}>{s.text}</span>;
        if (s.kind === "del") {
          if (show === "after") return null;
          return (
            <del key={i} className="text-[var(--muted)] decoration-[var(--faint)]">
              {s.text}
            </del>
          );
        }
        if (show === "before") return null;
        return (
          <ins key={i} className="no-underline [text-decoration:underline_var(--accent)_1.5px] underline-offset-[3px]">
            {s.text}
          </ins>
        );
      })}
    </>
  );
}
