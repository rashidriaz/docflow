import { useCallback } from "react";
import type { MouseEvent } from "react";

// Cursor-follow highlight: tracks the pointer within whatever element this
// handler is attached to and exposes its position as --spot-x/--spot-y CSS
// vars, consumed by a Tailwind arbitrary-value radial-gradient utility
// (see spotlightClasses) rather than a hand-written CSS class.
export function useSpotlight(): (e: MouseEvent<HTMLElement>) => void {
  return useCallback((e: MouseEvent<HTMLElement>) => {
    const el = e.currentTarget;
    const rect = el.getBoundingClientRect();
    el.style.setProperty("--spot-x", `${String(e.clientX - rect.left)}px`);
    el.style.setProperty("--spot-y", `${String(e.clientY - rect.top)}px`);
  }, []);
}

// Append to any relatively-positioned, overflow-hidden element. Sized via
// the radius argument (large surfaces like cards/dropzones vs. small icon
// buttons want different spot sizes).
export function spotlightClasses(radiusPx: number): string {
  return (
    "relative overflow-hidden isolate " +
    "before:pointer-events-none before:absolute before:inset-0 before:opacity-0 before:transition-opacity before:duration-300 " +
    `before:bg-[radial-gradient(${String(radiusPx)}px_circle_at_var(--spot-x,50%)_var(--spot-y,50%),rgba(255,255,255,0.14),transparent_70%)] ` +
    "hover:before:opacity-100"
  );
}
