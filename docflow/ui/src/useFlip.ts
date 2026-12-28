import { useLayoutEffect, useRef } from "react";
import type { RefObject } from "react";

// FLIP (First, Last, Invert, Play) reorder animation for a keyed list.
// Children must carry data-flip-key matching `keys`. When filtering or
// adding/removing files reshuffles the list, each surviving row slides
// smoothly from its old position to its new one instead of snapping --
// plain CSS can't do this alone since it needs each row's old screen
// position, which only JS can measure.
export function useFlip(keys: string[]): RefObject<HTMLDivElement | null> {
  const containerRef = useRef<HTMLDivElement>(null);
  const prevRects = useRef(new Map<string, DOMRect>());

  useLayoutEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    for (const child of Array.from(container.children)) {
      const el = child as HTMLElement;
      const key = el.dataset.flipKey;
      if (!key) continue;

      const prev = prevRects.current.get(key);
      const next = el.getBoundingClientRect();

      if (prev) {
        const dx = prev.left - next.left;
        const dy = prev.top - next.top;
        if (dx || dy) {
          el.style.transition = "none";
          el.style.transform = `translate(${String(dx)}px, ${String(dy)}px)`;
          requestAnimationFrame(() => {
            el.style.transition = "transform 420ms cubic-bezier(0.22, 1, 0.36, 1)";
            el.style.transform = "";
          });
        }
      }
      prevRects.current.set(key, next);
    }

    const seen = new Set(keys);
    for (const key of prevRects.current.keys()) {
      if (!seen.has(key)) prevRects.current.delete(key);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- intentionally re-runs on every keys change only
  }, [keys.join("|")]);

  return containerRef;
}
