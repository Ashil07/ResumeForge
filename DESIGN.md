# ResumeForge design system

**Direction:** editorial minimalism with modern SaaS restraint, in an ink-and-proofreading
vernacular. The product's one idea, *every line has a source*, is the signature:
superscript **citations** on resume lines, **marginal notes** for evidence,
**highlighter marks** on the job description, and a proofreader's **strike-through**
for claims that were cut. Spend boldness there; keep everything else quiet.

Source of truth for tokens: `frontend/src/app/globals.css`.

## Colour

| Token | Light | Dark | Use |
|---|---|---|---|
| `--bg` paper | `#f6f7f9` | `#11141b` | page background (cool, never cream) |
| `--panel` sheet | `#ffffff` | `#181c25` | surfaces, the resume document |
| `--fg` ink | `#1b2230` | `#e4e7ee` | text |
| `--muted` / `--faint` | `#5d6677` / `#8a92a1` | `#9aa2b2` / `#6f7787` | secondary text |
| `--line` / `--line-strong` | `#e3e6ec` / `#cdd2db` | `#262b37` / `#353b4a` | hairlines, borders |
| `--accent` ultramarine | `#2b3fbf` | `#9aa9ff` | primary actions, citations, focus |
| `--ok` / `--warn` / `--danger` | `#1f7a55` / `#9a6400` / `#b4233a` | lifted | verified / partly supported / removed |
| `--hl-ok` / `--hl-warn` / `--hl-miss` | tints | dark tints | job-description highlighter |

Theme: follows the OS by default; the toggle stores `light`/`dark` in `localStorage`
(`rf-theme`) and an inline script in `<head>` applies it before paint (no flash).

## Type

- **Newsreader** (serif, optical sizes): headlines (`.display`, `.h-page`, `.h-section`),
  the resume sheet (`.sheet`), quoted evidence.
- **Schibsted Grotesk**: interface text, 15px base.
- Sentence case everywhere. No ALL-CAPS eyebrow labels (resume section headings use
  small caps inside the sheet, as a typeset document would), no monospace labels
  (except raw evidence IDs), no `→` on buttons, no `A · B · C` joins.
- Numbers that compare use `.num` (tabular figures).

## Components (in `@layer components`)

Utilities must be able to override them, so they live in a layer:
`.card` (one radius, one hairline, no shadow), `.sheet`, `.input`, `.btn`,
`.btn-ghost`, `.link`, `.cite`, `mark.hl`, `.struck`.

## Layout

- Left-aligned; max width 72rem; 16px gutters on phones.
- Sections are separated by whitespace and a hairline rule where the break means
  something, not by stacks of identical cards.
- Resume Studio: agent rail on the left, the sheet in the centre, the evidence lens in a
  right margin column (`xl`), or a bottom sheet on smaller screens.
- Numbered markers only for true sequences.

## Motion

Tokens: `--ease-out: cubic-bezier(0.23, 1, 0.32, 1)` for entrances, and
`--ease-in-out: cubic-bezier(0.77, 0, 0.175, 1)` for on-screen drawing. Only `transform`,
`opacity` and, for the highlighter, `background-size` are animated.

| Where | What | Why |
|---|---|---|
| Every `.btn` / `.btn-ghost` | Directional fill (`components/ButtonFx.tsx`): a disc grows from the pointer's entry point (600 ms, `cubic-bezier(0.22, 1, 0.36, 1)`) and retreats to its exit point (450 ms ease-in-out). Modelled on afterbyte-studio. Interruptible, skipped for touch | Feedback |
| Landing hero, on load | The one orchestrated sequence: headline, text and buttons rise in (90 ms stagger); the specimen resume's lines arrive, citations pop, the Kubernetes line is struck through, then the source note appears (~2.6 s total) | Explanation |
| Landing, on scroll | Section headings reveal once (12 px rise); the agent graph replays a run step by step; the job description's highlights sweep in like a pen | Explanation |
| Studio | The active agent step pulses | State indication |

Hidden start states apply only under `html.js` (set by the head script), so content is
never invisible without JS. `prefers-reduced-motion` drops every animation to its end
state and disables the button fill (plain colour hover instead). The app's working
screens get no decorative motion: they're used many times a day.

## Signature components

| Component | File |
|---|---|
| Citation specimen (landing hero) | `components/landing/CitationSpecimen.tsx` |
| Agent graph (live + static) | `components/AgentGraph.tsx` |
| JD highlighter | `components/JdHighlight.tsx` (spans from the API's `jd_mentions`) |
| Evidence lens + word diff | `components/studio/EvidenceLens.tsx`, `lib/diff.ts` |
| Fact-check receipts | `components/studio/Receipts.tsx` |
