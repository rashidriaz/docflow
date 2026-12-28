import type { JSX } from "react";
import { useEffect, useState } from "react";
import type { DragEvent, RefObject } from "react";
import {
  FolderIcon,
  PlayIcon,
  StopIcon,
  OpenIcon,
  CloseIcon,
  CheckIcon,
  SearchIcon,
  AlertIcon,
  CopyIcon,
} from "../icons.js";
import type { FileItem, FileStatus } from "../types.js";
import { AnimatedNumber } from "./AnimatedNumber.js";
import { useSpotlight, spotlightClasses } from "../useSpotlight.js";
import { useFlip } from "../useFlip.js";

const STATUS_LABEL: Record<FileStatus, string> = {
  ready: "Ready",
  converting: "Converting",
  done: "Done",
  error: "Error",
};

const PRESS = "transition-transform duration-150 active:scale-95";

function formatElapsed(ms: number): string {
  const totalSeconds = Math.max(0, Math.round(ms / 1000));
  const m = Math.floor(totalSeconds / 60);
  const s = totalSeconds % 60;
  return m > 0 ? `${String(m)}m ${String(s)}s` : `${String(s)}s`;
}

// Elapsed time from when a file started converting to when it finished --
// ticks live once a second while converting, freezes once done/errored.
function FileTimer({ startedAt, finishedAt, status }: Pick<FileItem, "startedAt" | "finishedAt" | "status">): JSX.Element | null {
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    if (status !== "converting" || finishedAt !== null) return;
    const id = setInterval(() => {
      setNow(Date.now());
    }, 1000);
    return (): void => {
      clearInterval(id);
    };
  }, [status, finishedAt]);

  if (startedAt === null) return null;
  const end = finishedAt ?? now;
  return <span className="file-timer">{formatElapsed(end - startedAt)}</span>;
}

interface DestinationBarProps {
  outputDir: string;
  onChange: () => void;
  onOpen: () => void;
}

export function DestinationBar({ outputDir, onChange, onOpen }: DestinationBarProps): JSX.Element {
  const onSpot = useSpotlight();
  return (
    <div className="destination glass">
      <span className="destination-icon">
        <FolderIcon width={16} height={16} />
      </span>
      <span className="destination-label">Output folder:</span>
      <span className={`destination-path${outputDir ? "" : " unset"}`} title={outputDir}>
        {outputDir || "No output folder set — choose one to enable conversion"}
      </span>
      <button className={`btn ${spotlightClasses(80)} ${PRESS}`} onMouseMove={onSpot} onClick={onChange}>
        Change
      </button>
      <button
        className={`btn ${spotlightClasses(80)} ${PRESS}`}
        onMouseMove={onSpot}
        onClick={onOpen}
        disabled={!outputDir}
      >
        Open Folder
      </button>
    </div>
  );
}

interface FileRowProps {
  file: FileItem;
  onToggleSelect: (path: string, selected: boolean) => void;
  onConvert: (path: string) => void;
  onStop: (path: string) => void;
  onOpen: (path: string) => void;
  onRemove: (path: string) => void;
}

function FileRow({ file, onToggleSelect, onConvert, onStop, onOpen, onRemove }: FileRowProps): JSX.Element {
  const onSpot = useSpotlight();
  return (
    <div
      data-flip-key={file.path}
      className={`file-row ${spotlightClasses(220)} ${file.status === "converting" ? " is-converting" : ""}`}
      onMouseMove={onSpot}
    >
      <div
        className={`checkbox relative z-10 transition-transform duration-150 active:scale-90 hover:scale-110${file.selected ? " checked" : ""}`}
        onClick={() => {
          onToggleSelect(file.path, !file.selected);
        }}
        onKeyDown={(e) => {
          if (e.key === " " || e.key === "Enter") {
            e.preventDefault();
            onToggleSelect(file.path, !file.selected);
          }
        }}
        role="checkbox"
        aria-checked={file.selected}
        aria-label={`Select ${file.name}`}
        tabIndex={0}
      >
        <CheckIcon width={12} height={12} />
      </div>
      <div
        className={`file-ext-chip relative z-10 transition-transform duration-200 hover:scale-110${file.status === "converting" ? " pulsing" : ""}`}
      >
        {file.extensionDisplay}
      </div>
      <div className="file-meta relative z-10">
        <div className="file-name" title={file.name}>
          {file.name}
        </div>
        <div className="file-sub">
          {file.sizeDisplay}
          {file.status === "error" && file.errorMessage ? ` — ${file.errorMessage}` : ""}
          {(file.status === "converting" || file.status === "done") && file.startedAt !== null && (
            <>
              {" · "}
              <FileTimer startedAt={file.startedAt} finishedAt={file.finishedAt} status={file.status} />
            </>
          )}
        </div>
      </div>
      <span key={file.status} className={`pill pill-${file.status} relative z-10 animate-pop`}>
        {file.status === "error" && <AlertIcon width={11} height={11} />}
        {STATUS_LABEL[file.status]}
      </span>
      <div className="file-row-actions relative z-10">
        {file.status === "converting" ? (
          <button
            className="icon-btn danger transition-transform duration-150 hover:scale-110 active:scale-90"
            title="Stop"
            aria-label="Stop"
            onClick={() => {
              onStop(file.path);
            }}
          >
            <StopIcon width={15} height={15} />
          </button>
        ) : file.status === "done" ? (
          <>
            <button
              className="icon-btn accent transition-transform duration-150 hover:scale-110 active:scale-90"
              title="Open result"
            aria-label="Open result"
              onClick={() => {
                onOpen(file.outputPath || file.path);
              }}
            >
              <OpenIcon width={15} height={15} />
            </button>
            <button
              className="icon-btn transition-transform duration-150 hover:scale-110 active:scale-90"
              title="Copy output path"
            aria-label="Copy output path"
              onClick={() => {
                void navigator.clipboard.writeText(file.outputPath || file.path);
              }}
            >
              <CopyIcon width={14} height={14} />
            </button>
          </>
        ) : (
          <button
            className="icon-btn accent transition-transform duration-150 hover:scale-110 active:scale-90"
            title="Convert this file"
            aria-label="Convert this file"
            onClick={() => {
              onConvert(file.path);
            }}
          >
            <PlayIcon width={15} height={15} />
          </button>
        )}
        <button
          className="icon-btn danger transition-transform duration-150 hover:scale-110 hover:rotate-90 active:scale-90"
          title="Remove"
            aria-label="Remove"
          onClick={() => {
            onRemove(file.path);
          }}
        >
          <CloseIcon width={14} height={14} />
        </button>
      </div>
    </div>
  );
}

interface FileIntakeProps {
  folderPath: string;
  files: FileItem[];
  filterText: string;
  isConverting: boolean;
  onPickFolder: () => void;
  onPickFiles: () => void;
  onChangeSource: () => void;
  onFilterChange: (text: string) => void;
  onSelectAll: () => void;
  onDeselectAll: () => void;
  onToggleSelect: (path: string, selected: boolean) => void;
  onConvertSingle: (path: string) => void;
  onStopFile: (path: string) => void;
  onOpenFile: (path: string) => void;
  onRemoveFile: (path: string) => void;
}

export function FileIntake({
  folderPath,
  files,
  filterText,
  isConverting,
  onPickFolder,
  onPickFiles,
  onChangeSource,
  onFilterChange,
  onSelectAll,
  onDeselectAll,
  onToggleSelect,
  onConvertSingle,
  onStopFile,
  onOpenFile,
  onRemoveFile,
}: FileIntakeProps): JSX.Element {
  const [dragActive, setDragActive] = useState(false);
  const onSpot = useSpotlight();
  const hasFiles = files.length > 0;
  const visible = filterText
    ? files.filter((f) => f.name.toLowerCase().includes(filterText.toLowerCase()))
    : files;
  const flipRef = useFlip(visible.map((f) => f.path));

  const handleDrop = (e: DragEvent<HTMLDivElement>): void => {
    e.preventDefault();
    setDragActive(false);
    // Browsers (and QWebEngine) expose dropped paths only via File objects
    // with no real filesystem path -- the desktop bridge's own native
    // picker is the real intake path; this just reacts visually and
    // defers to it, same as the drag affordance.
    onPickFiles();
  };

  return (
    <section className="intake-card glass-raised enter">
      {hasFiles ? (
        <div className="dropzone-compact animate-rise">
          <FolderIcon width={14} height={14} />
          <span className="dropzone-compact-path" title={folderPath}>
            {folderPath || "Individual files"}
          </span>
          <button className={`btn ${spotlightClasses(70)} ${PRESS}`} onMouseMove={onSpot} onClick={onChangeSource}>
            Change
          </button>
        </div>
      ) : (
        <div
          className={`dropzone ${spotlightClasses(260)}${dragActive ? " drag-active" : ""}`}
          onMouseMove={onSpot}
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={() => {
            setDragActive(false);
          }}
          onDrop={handleDrop}
        >
          <div className="dropzone-icon relative z-10 transition-transform duration-300 hover:scale-110 hover:-rotate-6">
            <FolderIcon width={22} height={22} />
          </div>
          <div className="dropzone-title relative z-10">Drag & drop files or a folder</div>
          <div className="dropzone-hint relative z-10">PDF, DOCX, PPTX, XLSX, HTML, CSV, and scanned images</div>
          <div className="dropzone-actions">
            <button className={`btn ${spotlightClasses(90)} ${PRESS}`} onMouseMove={onSpot} onClick={onPickFolder}>
              Choose Folder
            </button>
            <button className={`btn ${spotlightClasses(90)} ${PRESS}`} onMouseMove={onSpot} onClick={onPickFiles}>
              Choose Files
            </button>
          </div>
        </div>
      )}

      {/* In-place expand: always mounted so grid-template-rows can animate
          between 0fr (collapsed) and 1fr (expanded) instead of the bar
          snapping in/out with the hasFiles conditional. */}
      <div
        className={`grid transition-[grid-template-rows] duration-300 ease-out ${hasFiles ? "grid-rows-[1fr]" : "grid-rows-[0fr]"}`}
      >
        <div className="overflow-hidden min-h-0">
          <div className="filter-bar">
            <span className="filter-count">
              {visible.length === files.length ? (
                <>
                  <AnimatedNumber value={files.length} /> file{files.length === 1 ? "" : "s"}
                </>
              ) : (
                <>
                  <AnimatedNumber value={visible.length} /> of <AnimatedNumber value={files.length} />
                </>
              )}
            </span>
            <button className={`btn ${PRESS}`} onClick={onSelectAll} disabled={isConverting}>
              All
            </button>
            <button className={`btn ${PRESS}`} onClick={onDeselectAll} disabled={isConverting}>
              None
            </button>
            <div className="header-spacer" />
            <div className="search-field">
              <SearchIcon width={13} height={13} />
              <input
                placeholder="Filter files…"
                value={filterText}
                onChange={(e) => {
                  onFilterChange(e.target.value);
                }}
              />
            </div>
          </div>
        </div>
      </div>

      <div className="file-list" ref={flipRef as RefObject<HTMLDivElement>}>
        {!hasFiles ? null : visible.length === 0 ? (
          <div className="empty-state animate-rise">No files match "{filterText}".</div>
        ) : (
          visible.map((f) => (
            <FileRow
              key={f.path}
              file={f}
              onToggleSelect={onToggleSelect}
              onConvert={onConvertSingle}
              onStop={onStopFile}
              onOpen={onOpenFile}
              onRemove={onRemoveFile}
            />
          ))
        )}
      </div>
    </section>
  );
}
