// Mirrors resources/logo.svg (the native window/taskbar icon) so the header
// mark and the app icon are the same design, not two different logos: a
// document with a folded corner and a table grid -- the product's actual
// differentiator (real table structure, not flattened text) rather than a
// generic markdown arrow.
import type { JSX } from "react";

interface LogoProps {
  size?: number;
  className?: string;
}

export function Logo({ size = 26, className }: LogoProps): JSX.Element {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 32 32"
      fill="none"
      className={className}
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="docflow-logo-g" x1="0" y1="0" x2="32" y2="32" gradientUnits="userSpaceOnUse">
          <stop offset="0" stopColor="#8891FF" />
          <stop offset="1" stopColor="#6E7BFF" />
        </linearGradient>
      </defs>
      <rect width="32" height="32" rx="8" fill="url(#docflow-logo-g)" />
      <path
        d="M9 6h8l6 6v14a1 1 0 0 1-1 1H9a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1Z"
        fill="white"
        fillOpacity="0.95"
      />
      <path d="M17 6v5a1 1 0 0 0 1 1h5" fill="none" stroke="#6E7BFF" strokeOpacity="0.3" strokeWidth="1" />
      <g stroke="#6E7BFF" strokeWidth="1.4" strokeLinecap="round">
        <line x1="11" y1="15" x2="21" y2="15" />
        <line x1="11" y1="19" x2="21" y2="19" />
        <line x1="11" y1="23" x2="21" y2="23" />
        <line x1="16" y1="12.5" x2="16" y2="25.5" />
      </g>
    </svg>
  );
}
