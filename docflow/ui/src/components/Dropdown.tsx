import type { JSX } from "react";
import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { CheckIcon, ChevronDownIcon } from "../icons.js";

interface DropdownOption<T extends string> {
  value: T;
  label: string;
}

interface PanelPosition {
  top: number;
  left: number;
  width: number;
}

// The panel is portaled to document.body and positioned with `fixed`
// (computed from the trigger's own rect) instead of living inside the
// settings sheet's DOM. Two unrelated bugs both required this:
//   1. Each .settings-card has its own stacking context (backdrop-filter),
//      so an absolutely-positioned panel's z-index can't beat a later
//      sibling card's content, regardless of how high the z-index is.
//   2. A plain absolutely-positioned descendant stretches the sheet-body's
//      scrollable area, scrolling the whole modal instead of just the
//      dropdown's own list.
// Outside-click uses a pointerdown listener checking real DOM containment
// of both the trigger and the portaled panel (not onBlur/relatedTarget --
// that check assumes the panel is a DOM descendant of the trigger wrapper,
// which is false once it's portaled, and would close the panel before a
// click on one of its own options could register).
function useDropdown(triggerRef: React.RefObject<HTMLButtonElement>): {
  open: boolean;
  setOpen: (v: boolean) => void;
  panelRef: React.RefObject<HTMLDivElement>;
  pos: PanelPosition;
} {
  const [open, setOpenRaw] = useState(false);
  const [pos, setPos] = useState<PanelPosition>({ top: 0, left: 0, width: 0 });
  const panelRef = useRef<HTMLDivElement>(null);

  const setOpen = (v: boolean): void => {
    if (v && triggerRef.current) {
      const r = triggerRef.current.getBoundingClientRect();
      setPos({ top: r.bottom + 6, left: r.left, width: r.width });
    }
    setOpenRaw(v);
  };

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (e: PointerEvent): void => {
      const target = e.target as Node;
      if (triggerRef.current?.contains(target) || panelRef.current?.contains(target)) return;
      setOpenRaw(false);
    };
    document.addEventListener("pointerdown", onPointerDown, true);
    return (): void => {
      document.removeEventListener("pointerdown", onPointerDown, true);
    };
  }, [open, triggerRef]);

  return { open, setOpen, panelRef, pos };
}

interface DropdownProps<T extends string> {
  value: T;
  options: DropdownOption<T>[];
  onChange: (value: T) => void;
  disabled?: boolean;
}

export function Dropdown<T extends string>({ value, options, onChange, disabled }: DropdownProps<T>): JSX.Element {
  const triggerRef = useRef<HTMLButtonElement>(null);
  const { open, setOpen, panelRef, pos } = useDropdown(triggerRef);
  const current = options.find((o) => o.value === value);

  return (
    <>
      <button
        ref={triggerRef}
        type="button"
        className="select-input dropdown-trigger"
        disabled={disabled}
        aria-haspopup="listbox"
        aria-expanded={open}
        onClick={() => {
          setOpen(!open);
        }}
        onKeyDown={(e) => {
          if (e.key === "Escape") setOpen(false);
        }}
      >
        <span>{current?.label ?? value}</span>
        <ChevronDownIcon width={14} height={14} className={`dropdown-chevron${open ? " open" : ""}`} />
      </button>
      {open &&
        createPortal(
          <div
            ref={panelRef}
            className="dropdown-panel animate-rise"
            style={{ top: pos.top, left: pos.left, minWidth: pos.width }}
            role="listbox"
          >
            {options.map((o) => (
              <button
                key={o.value}
                type="button"
                role="option"
                aria-selected={o.value === value}
                className={`dropdown-option${o.value === value ? " selected" : ""}`}
                onClick={() => {
                  onChange(o.value);
                  setOpen(false);
                }}
              >
                <span>{o.label}</span>
                {o.value === value && <CheckIcon width={13} height={13} />}
              </button>
            ))}
          </div>,
          document.body,
        )}
    </>
  );
}

interface MultiSelectDropdownProps {
  values: string[];
  options: DropdownOption<string>[];
  onChange: (values: string[]) => void;
  disabled?: boolean;
}

export function MultiSelectDropdown({ values, options, onChange, disabled }: MultiSelectDropdownProps): JSX.Element {
  const triggerRef = useRef<HTMLButtonElement>(null);
  const { open, setOpen, panelRef, pos } = useDropdown(triggerRef);
  const label =
    values.length === 0
      ? "Select languages…"
      : values.map((v) => options.find((o) => o.value === v)?.label ?? v).join(", ");

  return (
    <>
      <button
        ref={triggerRef}
        type="button"
        className="select-input dropdown-trigger"
        disabled={disabled}
        aria-haspopup="listbox"
        aria-expanded={open}
        onClick={() => {
          setOpen(!open);
        }}
        onKeyDown={(e) => {
          if (e.key === "Escape") setOpen(false);
        }}
      >
        <span className="dropdown-trigger-label" title={label}>
          {label}
        </span>
        <ChevronDownIcon width={14} height={14} className={`dropdown-chevron${open ? " open" : ""}`} />
      </button>
      {open &&
        createPortal(
          <div
            ref={panelRef}
            className="dropdown-panel animate-rise"
            style={{ top: pos.top, left: pos.left, minWidth: pos.width }}
            role="listbox"
            aria-multiselectable="true"
          >
            {options.map((o) => {
              const checked = values.includes(o.value);
              return (
                <button
                  key={o.value}
                  type="button"
                  role="option"
                  aria-selected={checked}
                  className={`dropdown-option${checked ? " selected" : ""}`}
                  onClick={() => {
                    onChange(checked ? values.filter((v) => v !== o.value) : [...values, o.value]);
                  }}
                >
                  <span>{o.label}</span>
                  {checked && <CheckIcon width={13} height={13} />}
                </button>
              );
            })}
          </div>,
          document.body,
        )}
    </>
  );
}
