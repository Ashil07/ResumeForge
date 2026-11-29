"use client";

import { useEffect, useRef, useState, type ElementType, type ReactNode } from "react";

/** True once the element's top edge has scrolled into the lower part of the viewport.
 *  Fires once. Uses threshold 0 + a bottom margin rather than a visible-ratio threshold,
 *  so elements taller than the screen (long tables on phones) still trigger. */
export function useInView<T extends Element>(bottomMarginPct = 12) {
  const ref = useRef<T>(null);
  const [inView, setInView] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el || inView) return;
    if (!("IntersectionObserver" in window)) {
      setInView(true);
      return;
    }
    const io = new IntersectionObserver(
      (entries) => {
        if (entries.some((e) => e.isIntersecting)) {
          setInView(true);
          io.disconnect();
        }
      },
      { threshold: 0, rootMargin: `0px 0px -${bottomMarginPct}% 0px` },
    );
    io.observe(el);
    return () => io.disconnect();
  }, [inView, bottomMarginPct]);
  return { ref, inView };
}

/** Fades and rises its content in the first time it scrolls into view. */
export function Reveal({
  as: Tag = "div",
  delay = 0,
  className = "",
  children,
}: {
  as?: ElementType;
  delay?: number;
  className?: string;
  children: ReactNode;
}) {
  const { ref, inView } = useInView<HTMLElement>();
  return (
    <Tag
      ref={ref}
      className={`reveal ${className}`}
      data-shown={inView ? "" : undefined}
      style={{ "--d": `${delay}ms` } as React.CSSProperties}
    >
      {children}
    </Tag>
  );
}
