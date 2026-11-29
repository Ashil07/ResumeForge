"use client";

import { useEffect } from "react";

/**
 * Directional fill for every .btn / .btn-ghost (after afterbyte-studio's buttons).
 *
 * On pointer enter, a disc centred on the entry point scales from 0 to 1 and floods
 * the button; on leave it re-centres on the exit point and shrinks back to 0.
 * Grow: 600 ms, cubic-bezier(0.22, 1, 0.36, 1). Shrink: 450 ms ease-in-out.
 *
 * Mounted once in the root layout; uses event delegation, so no button needs extra
 * markup. Skipped for touch input, disabled buttons and prefers-reduced-motion
 * (those keep the plain CSS hover colour).
 */

const SELECTOR = ".btn, .btn-ghost";
const GROW = { duration: 600, easing: "cubic-bezier(0.22, 1, 0.36, 1)" };
const SHRINK = { duration: 450, easing: "cubic-bezier(0.65, 0, 0.35, 1)" };

interface FxState {
  disc: HTMLSpanElement;
  anim: Animation | null;
}

const states = new WeakMap<HTMLElement, FxState>();

function ensureDisc(btn: HTMLElement): FxState {
  let st = states.get(btn);
  if (st) return st;
  const fill = document.createElement("span");
  fill.className = "btn-fill";
  fill.setAttribute("aria-hidden", "true");
  const disc = document.createElement("span");
  disc.className = "btn-fill-disc";
  fill.appendChild(disc);
  btn.prepend(fill);
  st = { disc, anim: null };
  states.set(btn, st);
  return st;
}

/** Radius that reaches the farthest corner from (x, y), plus a hair for anti-aliasing. */
function radiusFrom(x: number, y: number, w: number, h: number): number {
  return Math.max(Math.hypot(x, y), Math.hypot(w - x, y), Math.hypot(x, h - y), Math.hypot(w - x, h - y)) + 2;
}

function animate(btn: HTMLElement, clientX: number, clientY: number, entering: boolean) {
  const st = ensureDisc(btn);
  const rect = btn.getBoundingClientRect();
  const x = Math.min(Math.max(clientX - rect.left, 0), rect.width);
  const y = Math.min(Math.max(clientY - rect.top, 0), rect.height);
  const r = radiusFrom(x, y, rect.width, rect.height);

  // Start from wherever the disc is right now, so interrupting never jumps.
  const current = getComputedStyle(st.disc).transform;
  const currentScale = current && current !== "none" ? new DOMMatrixReadOnly(current).a : 0;
  st.anim?.cancel();

  const size = `${r * 2}px`;
  st.disc.style.width = size;
  st.disc.style.height = size;
  const at = `translate(${x - r}px, ${y - r}px)`;

  const from = entering ? Math.min(currentScale, 1) : currentScale;
  const to = entering ? 1 : 0;
  if (!entering && from === 0) return;
  st.anim = st.disc.animate(
    [{ transform: `${at} scale(${from})` }, { transform: `${at} scale(${to})` }],
    { ...(entering ? GROW : SHRINK), fill: "forwards" },
  );
}

export function ButtonFx() {
  useEffect(() => {
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
    if (!("animate" in HTMLElement.prototype)) return;

    const usable = (b: HTMLElement | null): b is HTMLElement =>
      !!b && !(b as HTMLButtonElement).disabled && b.getAttribute("aria-disabled") !== "true";

    const onOver = (e: PointerEvent) => {
      if (reduce.matches || e.pointerType === "touch") return;
      const btn = (e.target as Element | null)?.closest<HTMLElement>(SELECTOR) ?? null;
      if (!usable(btn)) return;
      if (e.relatedTarget instanceof Node && btn.contains(e.relatedTarget)) return; // moving within
      animate(btn, e.clientX, e.clientY, true);
    };
    const onOut = (e: PointerEvent) => {
      if (e.pointerType === "touch") return;
      const btn = (e.target as Element | null)?.closest<HTMLElement>(SELECTOR) ?? null;
      if (!btn || !states.has(btn)) return;
      if (e.relatedTarget instanceof Node && btn.contains(e.relatedTarget)) return;
      animate(btn, e.clientX, e.clientY, false);
    };

    document.documentElement.dataset.btnFx = "on";
    document.addEventListener("pointerover", onOver);
    document.addEventListener("pointerout", onOut);
    return () => {
      delete document.documentElement.dataset.btnFx;
      document.removeEventListener("pointerover", onOver);
      document.removeEventListener("pointerout", onOut);
    };
  }, []);

  return null;
}
