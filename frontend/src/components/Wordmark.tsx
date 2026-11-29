import Link from "next/link";

/** The wordmark: the name in the serif, with a superscript citation mark,
 *  the product's one idea (every line has a source) in miniature. */
export function Wordmark({ href = "/" }: { href?: string }) {
  return (
    <Link href={href} className="serif text-[1.35rem] font-medium tracking-tight text-[var(--fg)]">
      ResumeForge
      <span className="cite pointer-events-none" aria-hidden>
        1
      </span>
    </Link>
  );
}
