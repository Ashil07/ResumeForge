// Word-level diff (LCS). Small inputs only (a bullet against its source text).

export type Seg = { kind: "same" | "add" | "del"; text: string };

function tokens(s: string): string[] {
  return s.match(/\s+|[^\s]+/g) ?? [];
}

const norm = (t: string) => t.toLowerCase().replace(/[.,;:()"'!?]+$/g, "");

export function wordDiff(before: string, after: string): Seg[] {
  const a = tokens(before);
  const b = tokens(after);
  const n = a.length;
  const m = b.length;
  // dp[i][j] = LCS length of a[i:] and b[j:]
  const dp: number[][] = Array.from({ length: n + 1 }, () => new Array(m + 1).fill(0));
  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--) {
      dp[i][j] = norm(a[i]) === norm(b[j]) ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
    }
  }
  const out: Seg[] = [];
  const push = (kind: Seg["kind"], text: string) => {
    const last = out[out.length - 1];
    if (last && last.kind === kind) last.text += text;
    else out.push({ kind, text });
  };
  let i = 0;
  let j = 0;
  while (i < n && j < m) {
    if (norm(a[i]) === norm(b[j])) {
      push("same", b[j]);
      i++;
      j++;
    } else if (dp[i + 1][j] >= dp[i][j + 1]) {
      push("del", a[i++]);
    } else {
      push("add", b[j++]);
    }
  }
  while (i < n) push("del", a[i++]);
  while (j < m) push("add", b[j++]);
  return out;
}

/** Share of the output's words that appear unchanged in the source (0..1). */
export function overlap(segs: Seg[]): number {
  const count = (k: Seg["kind"]) =>
    segs.filter((s) => s.kind === k).reduce((n, s) => n + (s.text.match(/[^\s]+/g)?.length ?? 0), 0);
  const same = count("same");
  const total = same + count("add");
  return total ? same / total : 1;
}
