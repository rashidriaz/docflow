import type { JSX } from "react";

interface AnimatedNumberProps {
  value: number | string;
  className?: string;
}

// Remounting the span on every value change (via `key`) retriggers the
// animate-pop keyframe (registered in tokens.css's @theme) automatically --
// no manual animation-class bookkeeping, no library, just a quick "pop" each
// time a count changes so the eye catches it.
export function AnimatedNumber({ value, className }: AnimatedNumberProps): JSX.Element {
  return (
    <span key={value} className={`inline-block animate-pop tabular-nums ${className ?? ""}`}>
      {value}
    </span>
  );
}
