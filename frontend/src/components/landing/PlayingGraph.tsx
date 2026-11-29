"use client";

import { useEffect, useState } from "react";

import { AgentGraph, deriveStates, type GraphEvent } from "@/components/AgentGraph";

import { useInView } from "./Reveal";

/** The agent graph replaying a real run when it scrolls into view, step by step,
 *  ending paused on "Your review". Purpose: explanation. Reduced motion: final state. */
export function PlayingGraph({ events, stepMs = 280 }: { events: GraphEvent[]; stepMs?: number }) {
  const { ref, inView } = useInView<HTMLDivElement>(15);
  const [shown, setShown] = useState(0);

  useEffect(() => {
    if (!inView) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setShown(events.length);
      return;
    }
    let i = 0;
    const id = window.setInterval(() => {
      i += 1;
      setShown(i);
      if (i >= events.length) window.clearInterval(id);
    }, stepMs);
    return () => window.clearInterval(id);
  }, [inView, events.length, stepMs]);

  const done = shown >= events.length;
  const visible = events.slice(0, shown);
  const states = deriveStates({ events: visible, streaming: !done && inView, pending: done ? "review" : null });
  const rounds = visible.filter((e) => e.node === "resume_writer").length ? 2 : 0;

  return (
    <div ref={ref}>
      <AgentGraph states={states} events={visible} round={rounds} />
    </div>
  );
}
