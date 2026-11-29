import Link from "next/link";

import { CitationSpecimen } from "@/components/landing/CitationSpecimen";
import { JdDemo } from "@/components/landing/JdDemo";
import { PlayingGraph } from "@/components/landing/PlayingGraph";
import { Reveal } from "@/components/landing/Reveal";
import { ThemeToggle } from "@/components/ThemeToggle";
import { Wordmark } from "@/components/Wordmark";

const DEMO_EVENTS = [
  { node: "jd_analyzer", summary: "Analysed the job description" },
  { node: "requirement_extractor", summary: "12 requirements, 4 preferred" },
  { node: "evidence_retriever", summary: "Searched 46 items in your profile" },
  { node: "gap_analyzer", summary: "8 matched, 2 partial, 2 missing" },
  { node: "ask_user_gaps", summary: "You added Docker to your Study Buddy project" },
  { node: "resume_planner", summary: "2 projects, 1 internship, education first" },
  { node: "resume_writer", summary: "Round 2: rewrote 9 lines" },
  { node: "critic", summary: "Every bullet now leads with a verb" },
  { node: "fact_validator", summary: "All 14 lines supported" },
  { node: "ats_scorer", summary: "Estimated 86 out of 100" },
];

const CHECKS = [
  ["Keyword and skill match", "Required skills count fully, nice-to-haves half", "35%"],
  ["Semantic relevance", "How closely the whole resume reads like the job", "20%"],
  ["Parseability", "The exported PDF is read back to make sure nothing is lost", "15%"],
  ["Structure", "Standard headings, contact details, consistent dates", "15%"],
  ["Bullet quality", "Action verbs, real numbers, sensible length", "10%"],
  ["Keyword stuffing", "Points off for repeating terms to game the score", "5%"],
];

const COMPARE: [string, string, string][] = [
  ["Where content comes from", "The resume you upload, rewritten", "A full career profile, searched for evidence per requirement"],
  ["How it's written", "One AI generation", "Planned, written, critiqued and fact-checked by separate steps"],
  ["Invented skills", "Possible, and hard to spot", "Blocked: every line cites its source or is removed"],
  ["Matching", "Keyword counts", "Meaning and explicit mentions, with the evidence shown"],
  ["When something's missing", "It guesses", "It asks you, and only adds what you confirm"],
  ["Output", "One document", "A saved version for every application, as PDF or Word"],
];

const FAQ = [
  [
    "Can ResumeForge add a skill I don't have?",
    "No. Every line must cite an item in your career profile, and a fact-checker compares the two before you see the draft. Lines that can't be backed up are removed and listed with the reason. The only way a new skill gets in is if you confirm it when asked.",
  ],
  [
    "Is the ATS score a guarantee?",
    "No, it's an estimate. Every company's applicant tracking system is different, so ResumeForge shows the six checks behind the number and what would raise it, rather than promising a pass.",
  ],
  [
    "Do I need my current resume to start?",
    "It helps. Upload a PDF or Word file and ResumeForge turns it into a profile you review before anything is saved. You can also build the profile by hand, a section at a time.",
  ],
  [
    "What happens to my data?",
    "Your profile is only used to build your own resumes. You can delete any item, any application, or your whole account at any time, and deleting the account removes everything, including saved drafts.",
  ],
];

const style = (d: number) => ({ "--d": `${d}ms` }) as React.CSSProperties;

export default function Landing() {
  return (
    <div className="overflow-x-clip">
      <header className="enter-fade mx-auto flex max-w-6xl items-center gap-6 px-4 py-4 sm:px-6">
        <Wordmark />
        <nav className="hidden items-center gap-6 text-[14.5px] text-[var(--muted)] md:flex" aria-label="Page">
          <a href="#how" className="hover:text-[var(--fg)]">How it works</a>
          <a href="#honest" className="hover:text-[var(--fg)]">Fact-checking</a>
          <a href="#score" className="hover:text-[var(--fg)]">ATS estimate</a>
          <a href="#faq" className="hover:text-[var(--fg)]">Questions</a>
        </nav>
        <div className="ml-auto flex items-center gap-1 sm:gap-2">
          <ThemeToggle />
          <Link href="/login" className="rounded-md px-3 py-2 text-[14.5px] whitespace-nowrap text-[var(--muted)] hover:text-[var(--fg)]">
            Sign in
          </Link>
          <Link href="/register" className="btn hidden sm:inline-flex">
            Create your profile
          </Link>
        </div>
      </header>

      <main>
        {/* Hero: the one orchestrated load sequence. */}
        <section className="mx-auto grid max-w-6xl items-center gap-12 px-4 pt-10 pb-20 sm:px-6 sm:pt-16 lg:grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)] lg:gap-16 lg:pt-24 lg:pb-28">
          <div>
            <h1 className="display enter text-[clamp(2.6rem,1.4rem+4.4vw,4.6rem)]" style={style(0)}>
              A resume where every line has a source.
            </h1>
            <p className="enter mt-6 max-w-[34rem] text-[1.075rem] leading-relaxed text-[var(--muted)]" style={style(90)}>
              ResumeForge tailors your resume to each job from your own career history. Every bullet points back to the
              project, role or result it came from, and anything it can&apos;t back up is left out.
            </p>
            <div className="enter mt-9 flex flex-wrap gap-3" style={style(180)}>
              <Link href="/register" className="btn px-5">
                Create your profile
              </Link>
              <a href="#how" className="btn-ghost px-5">
                See how it works
              </a>
            </div>
            <p className="enter mt-6 text-[13.5px] text-[var(--faint)]" style={style(260)}>
              For students and early-career engineers applying to internships and first jobs.
            </p>
          </div>
          <CitationSpecimen />
        </section>

        {/* How it works */}
        <section id="how" className="scroll-mt-6 border-t border-[var(--line)]">
          <div className="mx-auto grid max-w-6xl gap-12 px-4 py-20 sm:px-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,24rem)] lg:gap-20 lg:py-28">
            <div>
              <Reveal as="h2" className="display text-[clamp(2rem,1.3rem+2.4vw,3rem)]">
                From job post to a resume you&apos;d defend in an interview.
              </Reveal>
              <Reveal delay={90} className="mt-6 max-w-[36rem] space-y-4 text-[1.025rem] leading-relaxed text-[var(--muted)]">
                <p>
                  Paste a job description. ResumeForge reads it, builds a checklist of what the employer wants, and searches
                  your career profile for proof of each item.
                </p>
                <p>
                  Where the profile is silent, it asks you instead of guessing. Then it writes a draft, critiques it,
                  fact-checks every claim against your evidence and estimates the ATS fit, revising up to three times
                  before you see anything.
                </p>
                <p>You read the result, ask for changes, and approve the version you send.</p>
              </Reveal>
            </div>
            <Reveal delay={120} className="rounded-lg border border-[var(--line)] bg-[var(--panel)] p-5 sm:p-6">
              <p className="mb-5 text-[13px] text-[var(--muted)]">A real run, replayed</p>
              <PlayingGraph events={DEMO_EVENTS} />
            </Reveal>
          </div>
        </section>

        {/* JD highlighter */}
        <section className="border-t border-[var(--line)] bg-[var(--panel)]">
          <div className="mx-auto max-w-6xl px-4 py-20 sm:px-6 lg:py-28">
            <div className="max-w-[40rem]">
              <Reveal as="h2" className="display text-[clamp(2rem,1.3rem+2.4vw,3rem)]">
                Read the job the way you match it.
              </Reveal>
              <Reveal as="p" delay={90} className="mt-5 text-[1.025rem] leading-relaxed text-[var(--muted)]">
                Every requirement in the posting is marked where it appears. Select a mark to see the evidence from your
                profile, or the question ResumeForge will ask you.
              </Reveal>
            </div>
            <Reveal delay={120} className="mt-10 rounded-lg border border-[var(--line)] bg-[var(--bg)] p-5 sm:p-8">
              <JdDemo />
            </Reveal>
          </div>
        </section>

        {/* Honest by design */}
        <section id="honest" className="scroll-mt-6 border-t border-[var(--line)]">
          <div className="mx-auto max-w-6xl px-4 py-20 sm:px-6 lg:py-28">
            <div className="max-w-[40rem]">
              <Reveal as="h2" className="display text-[clamp(2rem,1.3rem+2.4vw,3rem)]">
                Nothing goes in that you can&apos;t back up.
              </Reveal>
              <Reveal as="p" delay={90} className="mt-5 text-[1.025rem] leading-relaxed text-[var(--muted)]">
                AI resume tools are known for inventing skills that fall apart in the interview. ResumeForge checks each
                line against the profile item it cites, and marks the result.
              </Reveal>
            </div>
            <dl className="mt-12 grid gap-x-12 gap-y-10 md:grid-cols-3">
              <Reveal delay={0} className="border-t-2 border-[var(--ok)] pt-5">
                <dt className="font-medium">Verified</dt>
                <dd className="mt-2 text-[var(--muted)]">
                  Every tool, number and title is in your evidence. The wording may change to match the job; the facts
                  don&apos;t.
                </dd>
                <dd className="serif mt-4 text-[15px]">
                  Reduced report generation time by 40%
                  <span className="cite pointer-events-none">3</span>
                </dd>
              </Reveal>
              <Reveal delay={100} className="border-t-2 border-[var(--warn)] pt-5">
                <dt className="font-medium">Partly supported</dt>
                <dd className="mt-2 text-[var(--muted)]">
                  The skill is in your profile, just not in the item this line cites. You decide whether it stays.
                </dd>
                <dd className="serif mt-4 text-[15px]">
                  Built the API with FastAPI
                  <span className="cite pointer-events-none" data-verdict="partially_supported">4</span>
                </dd>
              </Reveal>
              <Reveal delay={200} className="border-t-2 border-[var(--danger)] pt-5">
                <dt className="font-medium">Removed</dt>
                <dd className="mt-2 text-[var(--muted)]">
                  Not supported anywhere in your profile. It&apos;s cut before you see the draft, and listed with the reason.
                </dd>
                <dd className="serif struck mt-4 text-[15px]">Led a team of five engineers</dd>
              </Reveal>
            </dl>
          </div>
        </section>

        {/* How it compares */}
        <section className="border-t border-[var(--line)] bg-[var(--panel)]">
          <div className="mx-auto max-w-6xl px-4 py-20 sm:px-6 lg:py-28">
            <Reveal as="h2" className="display max-w-[40rem] text-[clamp(2rem,1.3rem+2.4vw,3rem)]">
              Not another resume rewriter.
            </Reveal>
            <Reveal as="p" delay={90} className="mt-5 max-w-[40rem] text-[1.025rem] leading-relaxed text-[var(--muted)]">
              Most AI resume tools polish whatever you paste in. ResumeForge starts from everything you&apos;ve done and
              works backwards from the job.
            </Reveal>
            <Reveal delay={150} className="mt-12">
              <table className="w-full text-left text-[14.5px]">
                <caption className="sr-only">ResumeForge compared with typical AI resume builders</caption>
                <thead>
                  <tr className="border-b border-[var(--line-strong)] text-[13px] text-[var(--muted)]">
                    <th scope="col" className="hidden pb-2 pr-6 font-normal md:table-cell md:w-[22%]">&nbsp;</th>
                    <th scope="col" className="pb-2 pr-6 font-normal">Typical AI resume builder</th>
                    <th scope="col" className="pb-2 font-medium text-[var(--fg)]">ResumeForge</th>
                  </tr>
                </thead>
                <tbody>
                  {COMPARE.map(([topic, them, us]) => (
                    <tr key={topic} className="border-b border-[var(--line)] align-top">
                      <th scope="row" className="hidden py-4 pr-6 font-medium md:table-cell">{topic}</th>
                      <td className="py-4 pr-6 text-[var(--muted)]">
                        <span className="mb-1 block text-[12.5px] font-medium text-[var(--fg)] md:hidden">{topic}</span>
                        {them}
                      </td>
                      <td className="py-4">
                        <span className="mb-1 block text-[12.5px] md:hidden">&nbsp;</span>
                        {us}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Reveal>
          </div>
        </section>

        {/* ATS estimate */}
        <section id="score" className="scroll-mt-6 border-t border-[var(--line)]">
          <div className="mx-auto grid max-w-6xl gap-12 px-4 py-20 sm:px-6 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)] lg:gap-20 lg:py-28">
            <div>
              <Reveal as="h2" className="display text-[clamp(2rem,1.3rem+2.4vw,3rem)]">
                An ATS estimate you can actually read.
              </Reveal>
              <Reveal as="p" delay={90} className="mt-5 max-w-[34rem] text-[1.025rem] leading-relaxed text-[var(--muted)]">
                No two applicant tracking systems work the same way, so ResumeForge never promises a pass. It shows the
                six checks behind the number, how much each one counts, and what to fix.
              </Reveal>
            </div>
            <Reveal delay={120} className="self-start">
              <table className="w-full text-left text-[14.5px]">
                <caption className="sr-only">How the estimated ATS score is weighted</caption>
                <thead>
                  <tr className="border-b border-[var(--line-strong)] text-[13px] text-[var(--muted)]">
                    <th scope="col" className="pb-2 font-normal">Check</th>
                    <th scope="col" className="pb-2 text-right font-normal">Weight</th>
                  </tr>
                </thead>
                <tbody>
                  {CHECKS.map(([name, desc, w]) => (
                    <tr key={name} className="border-b border-[var(--line)]">
                      <td className="py-3.5 pr-4">
                        <span className="font-medium">{name}</span>
                        <span className="mt-0.5 block text-[13.5px] text-[var(--muted)]">{desc}</span>
                      </td>
                      <td className="num py-3.5 text-right align-top">{w}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Reveal>
          </div>
        </section>

        {/* FAQ */}
        <section id="faq" className="scroll-mt-6 border-t border-[var(--line)] bg-[var(--panel)]">
          <div className="mx-auto grid max-w-6xl gap-10 px-4 py-20 sm:px-6 lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)] lg:gap-20 lg:py-28">
            <Reveal as="h2" className="display text-[clamp(2rem,1.3rem+2.4vw,3rem)]">
              Questions people ask first.
            </Reveal>
            <Reveal delay={100} className="divide-y divide-[var(--line)] border-y border-[var(--line)]">
              {FAQ.map(([q, a]) => (
                <details key={q} className="group py-5">
                  <summary className="flex cursor-pointer list-none items-start justify-between gap-6 text-[1.05rem] font-medium [&::-webkit-details-marker]:hidden">
                    {q}
                    <span
                      className="mt-1 h-3.5 w-3.5 shrink-0 text-[var(--muted)] transition-transform duration-200 ease-[var(--ease-out)] group-open:rotate-45"
                      aria-hidden
                    >
                      <svg viewBox="0 0 14 14" fill="none" stroke="currentColor" strokeWidth="1.5">
                        <path d="M7 1v12M1 7h12" strokeLinecap="round" />
                      </svg>
                    </span>
                  </summary>
                  <p className="mt-3 max-w-[62ch] text-[var(--muted)]">{a}</p>
                </details>
              ))}
            </Reveal>
          </div>
        </section>

        {/* Closing */}
        <section className="border-t border-[var(--line)]">
          <div className="mx-auto max-w-6xl px-4 py-24 sm:px-6 lg:py-32">
            <Reveal as="h2" className="display max-w-[46rem] text-[clamp(2.2rem,1.4rem+3vw,3.6rem)]">
              Build your profile once. Tailor it for every application.
            </Reveal>
            <Reveal delay={100} className="mt-9 flex flex-wrap gap-3">
              <Link href="/register" className="btn px-5">
                Create your profile
              </Link>
              <Link href="/login" className="btn-ghost px-5">
                Sign in
              </Link>
            </Reveal>
          </div>
        </section>
      </main>

      <footer className="border-t border-[var(--line)]">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 py-8 text-[13.5px] text-[var(--muted)] sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <p>ResumeForge, a project by Mohammad Ashil and Manvith H Suvarna.</p>
          <a className="link" href="https://github.com/Ashil07/ResumeForge">Source on GitHub</a>
        </div>
      </footer>
    </div>
  );
}
