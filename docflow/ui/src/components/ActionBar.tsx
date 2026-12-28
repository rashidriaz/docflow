import type { JSX } from "react";
import { AnimatedNumber } from "./AnimatedNumber.js";
import { useSpotlight, spotlightClasses } from "../useSpotlight.js";

interface ActionBarProps {
  completed: number;
  total: number;
  isConverting: boolean;
  currentStatusLine: string;
  hasFiles: boolean;
  canConvert: boolean;
  selectedCount: number;
  onClearAll: () => void;
  onStopAll: () => void;
  onConvert: () => void;
}

const PRESS = "transition-transform duration-150 active:scale-95 hover:brightness-110";

export function ActionBar({
  completed,
  total,
  isConverting,
  currentStatusLine,
  hasFiles,
  canConvert,
  selectedCount,
  onClearAll,
  onStopAll,
  onConvert,
}: ActionBarProps): JSX.Element {
  const onSpot = useSpotlight();
  const pct = total > 0 ? Math.round((completed / total) * 100) : 0;
  const finished = !isConverting && total > 0 && completed === total;

  return (
    <div className="action-bar glass-raised">
      <div className="progress-block">
        <div
          className="progress-track"
          role="progressbar"
          aria-valuenow={isConverting || total > 0 ? pct : 0}
          aria-valuemin={0}
          aria-valuemax={100}
        >
          <div
            className={`progress-fill${isConverting || completed > 0 ? "" : " idle"} transition-[width] duration-500 ease-out`}
            style={{ width: isConverting || total > 0 ? `${String(pct)}%` : "6%" }}
          />
        </div>
        <div className={`progress-text${isConverting ? " live" : ""}`} aria-live="polite" aria-atomic="true">
          {isConverting && currentStatusLine ? (
            currentStatusLine
          ) : finished ? (
            <>
              Finished: <AnimatedNumber value={completed} /> of <AnimatedNumber value={total} /> converted.
            </>
          ) : isConverting ? (
            <>
              Converting <AnimatedNumber value={completed} /> of <AnimatedNumber value={total} />…
            </>
          ) : (
            "Ready to convert."
          )}
        </div>
      </div>
      <div className="action-buttons">
        <button
          className={`btn ${spotlightClasses(90)} ${PRESS}`}
          onMouseMove={onSpot}
          onClick={onClearAll}
          disabled={!hasFiles || isConverting}
        >
          Clear All
        </button>
        {isConverting && (
          <button className={`btn btn-danger ${PRESS}`} onClick={onStopAll}>
            Stop All
          </button>
        )}
        <button
          className={`btn btn-accent ${spotlightClasses(110)} ${PRESS}`}
          onMouseMove={onSpot}
          onClick={onConvert}
          disabled={!canConvert || isConverting}
        >
          <span className="relative z-10">
            {selectedCount > 0 ? (
              <>
                Convert (<AnimatedNumber value={selectedCount} />)
              </>
            ) : (
              "Convert"
            )}
          </span>
        </button>
      </div>
    </div>
  );
}
