// Minimal hand-drawn icon set, stroke-based to match the SF Symbols
// register the rest of the UI borrows from -- no icon-font/library
// dependency for a dozen glyphs.
import type { JSX, SVGProps } from "react";

type IconProps = SVGProps<SVGSVGElement>;

const base = { width: 18, height: 18, viewBox: "0 0 24 24", fill: "none" } as const;

export function SunIcon(p: IconProps): JSX.Element {
  return (
    <svg {...base} {...p}>
      <circle cx="12" cy="12" r="4.2" stroke="currentColor" strokeWidth="1.8" />
      <g stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
        <path d="M12 2.5v2.4M12 19.1v2.4M4.2 4.2l1.7 1.7M18.1 18.1l1.7 1.7M2.5 12h2.4M19.1 12h2.4M4.2 19.8l1.7-1.7M18.1 5.9l1.7-1.7" />
      </g>
    </svg>
  );
}

export function InfoIcon(p: IconProps): JSX.Element {
  return (
    <svg {...base} {...p}>
      <circle cx="12" cy="12" r="8.5" stroke="currentColor" strokeWidth="1.6" />
      <path d="M12 11v5.3" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
      <circle cx="12" cy="7.8" r="1" fill="currentColor" />
    </svg>
  );
}

export function ChevronDownIcon(p: IconProps): JSX.Element {
  return (
    <svg {...base} {...p}>
      <path d="M6 9.5 12 15l6-5.5" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function MoonIcon(p: IconProps): JSX.Element {
  return (
    <svg {...base} {...p}>
      <path
        d="M20 14.3A8.2 8.2 0 1 1 9.7 4a6.5 6.5 0 0 0 10.3 10.3Z"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function GearIcon(p: IconProps): JSX.Element {
  // A real gear silhouette (ring body + blocky teeth), not thin radiating
  // lines -- those read identically to SunIcon's rays at 18px.
  const teeth = Array.from({ length: 8 }, (_, i) => i * 45);
  return (
    <svg {...base} {...p}>
      <g fill="currentColor">
        {teeth.map((deg) => (
          <rect key={deg} x="10.5" y="1.3" width="3" height="4.4" rx="1" transform={`rotate(${String(deg)} 12 12)`} />
        ))}
      </g>
      <circle cx="12" cy="12" r="6.2" stroke="currentColor" strokeWidth="1.8" />
      <circle cx="12" cy="12" r="2.3" stroke="currentColor" strokeWidth="1.8" />
    </svg>
  );
}

export function FolderIcon(p: IconProps): JSX.Element {
  return (
    <svg {...base} {...p}>
      <path
        d="M3.5 6.8c0-.9.7-1.6 1.6-1.6h4.3l1.6 1.9h7.9c.9 0 1.6.7 1.6 1.6v8.5c0 .9-.7 1.6-1.6 1.6H5.1c-.9 0-1.6-.7-1.6-1.6Z"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function FileIcon(p: IconProps): JSX.Element {
  return (
    <svg {...base} {...p}>
      <path
        d="M6.5 3.6h7.1l4.4 4.4v12c0 .55-.45 1-1 1h-10.5c-.55 0-1-.45-1-1v-15.4c0-.55.45-1 1-1Z"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinejoin="round"
      />
      <path d="M13.4 3.6v4.4h4.4" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
    </svg>
  );
}

export function PlayIcon(p: IconProps): JSX.Element {
  return (
    <svg {...base} {...p}>
      <path d="M7.5 5.5v13l11-6.5Z" fill="currentColor" />
    </svg>
  );
}

export function StopIcon(p: IconProps): JSX.Element {
  return (
    <svg {...base} {...p}>
      <rect x="6.5" y="6.5" width="11" height="11" rx="2" fill="currentColor" />
    </svg>
  );
}

export function OpenIcon(p: IconProps): JSX.Element {
  return (
    <svg {...base} {...p}>
      <path
        d="M9.5 14.5 19 5M19 5h-5.5M19 5v5.5M18.5 13v5.3c0 .9-.7 1.6-1.6 1.6H5.6c-.9 0-1.6-.7-1.6-1.6V7.1c0-.9.7-1.6 1.6-1.6h5.3"
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function CopyIcon(p: IconProps): JSX.Element {
  return (
    <svg {...base} {...p}>
      <rect x="8.7" y="8.7" width="11" height="11" rx="2" stroke="currentColor" strokeWidth="1.6" />
      <path
        d="M15.3 6.7v-1a2 2 0 0 0-2-2H6.7a2 2 0 0 0-2 2v6.6a2 2 0 0 0 2 2h1"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function CloseIcon(p: IconProps): JSX.Element {
  return (
    <svg {...base} {...p}>
      <path d="M6 6l12 12M18 6 6 18" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

export function CheckIcon(p: IconProps): JSX.Element {
  return (
    <svg {...base} {...p}>
      <path
        d="M5 12.5 9.5 17 19 6.5"
        stroke="currentColor"
        strokeWidth="2.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function SearchIcon(p: IconProps): JSX.Element {
  return (
    <svg {...base} {...p}>
      <circle cx="10.6" cy="10.6" r="6.1" stroke="currentColor" strokeWidth="1.7" />
      <path d="m19.2 19.2-4.1-4.1" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
    </svg>
  );
}

export function ActivityIcon(p: IconProps): JSX.Element {
  return (
    <svg {...base} {...p}>
      <path
        d="M3.5 12h3.3l2-5.4 3.4 10.8 2-7.4 1.6 2h4.7"
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function AlertIcon(p: IconProps): JSX.Element {
  return (
    <svg {...base} {...p}>
      <path d="M12 3.8 21 19.2H3Z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
      <path d="M12 10v3.6" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
      <circle cx="12" cy="16.4" r="0.9" fill="currentColor" />
    </svg>
  );
}
