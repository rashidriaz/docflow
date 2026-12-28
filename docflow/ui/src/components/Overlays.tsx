import type { JSX } from "react";
import { useRef, useState } from "react";
import { createPortal } from "react-dom";
import { ActivityIcon, CloseIcon, FolderIcon, InfoIcon } from "../icons.js";
import type { ImageMode, Settings } from "../types.js";
import { Logo } from "./Logo.js";
import { useSpotlight, spotlightClasses } from "../useSpotlight.js";
import { Dropdown, MultiSelectDropdown } from "./Dropdown.js";

const PRESS = "transition-transform duration-150 active:scale-95";

const THREAD_OPTIONS = [1, 2, 4, 6, 8].map((n) => ({ value: String(n), label: String(n) }));

const IMAGE_MODE_OPTIONS: { value: ImageMode; label: string }[] = [
  { value: "off", label: "Off" },
  { value: "ollama", label: "Ollama (local)" },
];

// Tesseract's bundled language codes most likely to show up in real documents.
// Joined with "+" when more than one is picked -- the exact string Tesseract's
// own `-l` flag and pytesseract's `lang=` argument expect for multi-language OCR.
const OCR_LANGUAGE_OPTIONS = [
  { value: "eng", label: "English" },
  { value: "ara", label: "Arabic" },
  { value: "fra", label: "French" },
  { value: "deu", label: "German" },
  { value: "spa", label: "Spanish" },
  { value: "chi_sim", label: "Chinese (Simplified)" },
  { value: "chi_tra", label: "Chinese (Traditional)" },
  { value: "jpn", label: "Japanese" },
  { value: "kor", label: "Korean" },
  { value: "rus", label: "Russian" },
  { value: "hin", label: "Hindi" },
  { value: "urd", label: "Urdu" },
  { value: "por", label: "Portuguese" },
  { value: "ita", label: "Italian" },
  { value: "tur", label: "Turkish" },
];

// ---- Log drawer ----

interface LogDrawerProps {
  lines: string[];
}

export function LogDrawer({ lines }: LogDrawerProps): JSX.Element {
  const [open, setOpen] = useState(false);

  return (
    <>
      <button
        className={`btn btn-icon log-toggle glass-raised ${PRESS} hover:scale-105`}
        onClick={() => {
          setOpen((v) => !v);
        }}
        title="Activity log"
        aria-label="Activity log"
      >
        <span className={`inline-block transition-transform duration-300 ${open ? "rotate-180" : ""}`}>
          <ActivityIcon />
        </span>
      </button>
      {open && (
        <div className="log-drawer glass-raised animate-rise">
          <div className="log-drawer-header">
            <span>Activity</span>
            <button
              className={`icon-btn ${PRESS} hover:rotate-90`}
              onClick={() => {
                setOpen(false);
              }}
            >
              <CloseIcon width={14} height={14} />
            </button>
          </div>
          <div className="log-body">
            {lines.length === 0 ? (
              <span className="label-tertiary">Nothing yet.</span>
            ) : (
              lines.map((line, i) => (
                <div key={i} className="animate-rise">
                  {line}
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </>
  );
}

// ---- Settings sheet ----

interface ToggleRowProps {
  label: string;
  hint?: string;
  info?: string;
  checked: boolean;
  onChange: (value: boolean) => void;
}

const TOOLTIP_WIDTH = 240;
const TOOLTIP_MARGIN = 16;

function InfoTip({ text }: { text: string }): JSX.Element {
  // QtWebEngine's native tooltip widget doesn't reliably show the `title`
  // attribute, so the tooltip is rendered here instead, on hover/focus --
  // it works the same regardless of host (browser or embedded webview).
  // Portaled to document.body with a clamped fixed position so it can never
  // poke outside the modal/viewport, instead of a CSS-centered tooltip that
  // overflows near the modal's edge.
  const [pos, setPos] = useState<{ top: number; left: number } | null>(null);
  const wrapRef = useRef<HTMLSpanElement>(null);

  const show = (): void => {
    const r = wrapRef.current?.getBoundingClientRect();
    if (!r) return;
    const left = Math.min(
      Math.max(r.left + r.width / 2 - TOOLTIP_WIDTH / 2, TOOLTIP_MARGIN),
      window.innerWidth - TOOLTIP_WIDTH - TOOLTIP_MARGIN,
    );
    setPos({ top: r.top - 8, left });
  };
  const hide = (): void => {
    setPos(null);
  };

  return (
    <span ref={wrapRef} className="info-tip-wrap" onMouseEnter={show} onMouseLeave={hide}>
      <button type="button" className="info-tip" aria-label={text} onFocus={show} onBlur={hide}>
        <InfoIcon width={13} height={13} />
      </button>
      {pos &&
        createPortal(
          <span
            className="info-tooltip"
            role="tooltip"
            style={{ top: pos.top, left: pos.left, transform: "translateY(-100%)" }}
          >
            {text}
          </span>,
          document.body,
        )}
    </span>
  );
}

function ToggleRow({ label, hint, info, checked, onChange }: ToggleRowProps): JSX.Element {
  return (
    <div className="settings-row">
      <div>
        <div className="settings-row-label">
          {label}
          {info && <InfoTip text={info} />}
        </div>
        {hint && <div className="settings-row-hint">{hint}</div>}
      </div>
      <div
        className={`toggle transition-transform duration-150 active:scale-90${checked ? " on" : ""}`}
        role="switch"
        aria-checked={checked}
        aria-label={label}
        tabIndex={0}
        onClick={() => {
          onChange(!checked);
        }}
        onKeyDown={(e) => {
          if (e.key === " " || e.key === "Enter") {
            e.preventDefault();
            onChange(!checked);
          }
        }}
      >
        <div className="toggle-knob" />
      </div>
    </div>
  );
}

interface SettingsSheetProps {
  settings: Settings;
  onSave: (patch: Partial<Settings>) => void;
  onClose: () => void;
}

export function SettingsSheet({ settings, onSave, onClose }: SettingsSheetProps): JSX.Element {
  const onSpot = useSpotlight();
  const ollamaOpen = settings.imageMode === "ollama";
  const [closing, setClosing] = useState(false);

  const requestClose = (): void => {
    setClosing(true);
  };

  return (
    <div
      className={`overlay-backdrop${closing ? " closing" : ""}`}
      onClick={requestClose}
      onAnimationEnd={(e) => {
        if (closing && e.target === e.currentTarget) onClose();
      }}
    >
      <div
        className={`sheet glass-raised${closing ? " closing" : ""}`}
        onClick={(e) => {
          e.stopPropagation();
        }}
      >
        <div className="sheet-header">
          <span className="sheet-title">Settings</span>
          <button
            className={`icon-btn ${spotlightClasses(50)} ${PRESS} hover:rotate-90`}
            onMouseMove={onSpot}
            onClick={requestClose}
            aria-label="Close"
          >
            <CloseIcon width={16} height={16} />
          </button>
        </div>
        <div className="sheet-body">
          <div className="settings-section">
            <div className="section-label">Conversion</div>
            <div className="settings-card">
              <div className="settings-row">
                <div className="settings-row-label">
                  Parallel threads
                  <InfoTip text="How many pages convert at once. Higher uses more CPU/RAM and finishes faster; lower is gentler on a weaker machine." />
                </div>
                <Dropdown
                  value={String(settings.threads)}
                  options={THREAD_OPTIONS}
                  onChange={(v) => {
                    onSave({ threads: Number(v) });
                  }}
                />
              </div>
              <ToggleRow
                label="Remember last folder"
                checked={settings.rememberFolder}
                onChange={(v) => {
                  onSave({ rememberFolder: v });
                }}
              />
            </div>
          </div>

          <div className="settings-section">
            <div className="section-label">OCR</div>
            <div className="settings-card">
              <ToggleRow
                label="Enable OCR"
                hint="Reads text from scanned pages and images"
                checked={settings.ocrEnabled}
                onChange={(v) => {
                  onSave({ ocrEnabled: v });
                }}
              />
              <div className="settings-row">
                <div className="settings-row-label">
                  Language
                  <InfoTip text="Pick every language that appears in the document. For a document with both Arabic and English, select both — Tesseract runs its text recognition once per page using all selected languages together, not a separate pass per language." />
                </div>
                <MultiSelectDropdown
                  values={settings.ocrLanguage ? settings.ocrLanguage.split("+") : []}
                  options={OCR_LANGUAGE_OPTIONS}
                  onChange={(values) => {
                    onSave({ ocrLanguage: values.join("+") });
                  }}
                  disabled={!settings.ocrEnabled}
                />
              </div>
            </div>
          </div>

          <div className="settings-section">
            <div className="section-label">Images</div>
            <div className="settings-card">
              <div className="settings-row">
                <div className="settings-row-label">
                  Image description mode
                  <InfoTip text="Off leaves pictures as-is. Ollama (local) sends each picture to a local Ollama vision model to generate a text description — requires Ollama running on this machine." />
                </div>
                <Dropdown
                  value={settings.imageMode}
                  options={IMAGE_MODE_OPTIONS}
                  onChange={(v) => {
                    onSave({ imageMode: v });
                  }}
                />
              </div>
              {/* In-place expand: always mounted, grid-template-rows animates
                  0fr <-> 1fr instead of the fields snapping in/out. */}
              <div
                className={`grid transition-[grid-template-rows] duration-300 ease-out ${ollamaOpen ? "grid-rows-[1fr]" : "grid-rows-[0fr]"}`}
              >
                <div className="overflow-hidden min-h-0">
                  <div className="settings-row">
                    <div className="settings-row-label">Endpoint</div>
                    <input
                      className="text-input"
                      value={settings.ollamaEndpoint}
                      onChange={(e) => {
                        onSave({ ollamaEndpoint: e.target.value });
                      }}
                    />
                  </div>
                  <div className="settings-row">
                    <div className="settings-row-label">Model</div>
                    <input
                      className="text-input"
                      value={settings.ollamaModel}
                      onChange={(e) => {
                        onSave({ ollamaModel: e.target.value });
                      }}
                    />
                  </div>
                </div>
              </div>
              <ToggleRow
                label="Enable MarkItDown plugins"
                info="Lets third-party MarkItDown plugins run during conversion for formats they add support for. Only enable plugins you trust — they run arbitrary code against your documents."
                checked={settings.enablePlugins}
                onChange={(v) => {
                  onSave({ enablePlugins: v });
                }}
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// ---- Welcome overlay (first run) ----

interface WelcomeOverlayProps {
  onPickOutputDir: () => void;
}

export function WelcomeOverlay({ onPickOutputDir }: WelcomeOverlayProps): JSX.Element {
  const onSpot = useSpotlight();
  return (
    <div className="overlay-backdrop">
      <div className="sheet glass-raised welcome-body">
        <Logo size={56} className="mx-auto mb-4 rounded-2xl" />
        <div className="welcome-title">Welcome to DocFlow</div>
        <p className="welcome-copy">
          Choose a folder for converted files before you start. DocFlow writes every result there,
          preserving real layout and table structure from your source documents.
        </p>
        <button
          className={`btn btn-accent ${spotlightClasses(120)} ${PRESS}`}
          onMouseMove={onSpot}
          onClick={onPickOutputDir}
          style={{ margin: "0 auto" }}
        >
          <span className="relative z-10 inline-flex items-center gap-2">
            <FolderIcon width={16} height={16} />
            Choose Output Folder
          </span>
        </button>
      </div>
    </div>
  );
}
