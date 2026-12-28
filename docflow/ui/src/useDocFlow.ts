import { useEffect, useMemo, useState } from "react";
import { connectBridge } from "./bridge.js";
import { EMPTY_STATE } from "./types.js";
import type { DocFlowActions, DocFlowBridge, DocFlowState } from "./types.js";

interface UseDocFlowResult {
  state: DocFlowState;
  actions: DocFlowActions | null;
  ready: boolean;
}

// Single hook owning the bridge connection and the one state blob it emits.
// Every write-action is fire-and-forget: the bridge mutates its own state
// and pushes a fresh stateChanged snapshot, which lands back here and
// re-renders. No optimistic local state, no divergent sources of truth.
export function useDocFlow(): UseDocFlowResult {
  const [bridge, setBridge] = useState<DocFlowBridge | null>(null);
  const [state, setState] = useState<DocFlowState>(EMPTY_STATE);

  useEffect(() => {
    let cancelled = false;
    void connectBridge().then((b): void => {
      if (cancelled) return;
      setBridge(b);
      b.stateChanged.connect((json) => {
        setState(JSON.parse(json) as DocFlowState);
      });
      b.request_state();
    });
    return (): void => {
      cancelled = true;
    };
  }, []);

  const actions = useMemo<DocFlowActions | null>(() => {
    if (!bridge) return null;
    return {
      pickFolder: (): void => {
        bridge.pick_folder();
      },
      pickFiles: (): void => {
        bridge.pick_files();
      },
      pickOutputDir: (): void => {
        bridge.pick_output_dir();
      },
      startConversion: (paths): void => {
        bridge.start_conversion(paths ? JSON.stringify(paths) : "");
      },
      convertSingle: (path): void => {
        bridge.convert_single(path);
      },
      stopAll: (): void => {
        bridge.stop_all();
      },
      stopFile: (path): void => {
        bridge.stop_file(path);
      },
      removeFile: (path): void => {
        bridge.remove_file(path);
      },
      toggleSelect: (path, selected): void => {
        bridge.toggle_select(path, selected);
      },
      selectAll: (): void => {
        bridge.select_all();
      },
      deselectAll: (): void => {
        bridge.deselect_all();
      },
      setFilter: (text): void => {
        bridge.set_filter(text);
      },
      clearAll: (): void => {
        bridge.clear_all();
      },
      openFile: (path): void => {
        bridge.open_file(path);
      },
      openOutputFolder: (): void => {
        bridge.open_output_folder();
      },
      toggleTheme: (): void => {
        bridge.toggle_theme();
      },
      saveSettings: (patch): void => {
        bridge.save_settings(JSON.stringify(patch));
      },
    };
  }, [bridge]);

  return { state, actions, ready: bridge !== null };
}
