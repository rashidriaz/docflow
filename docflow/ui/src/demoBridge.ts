import type { DocFlowBridge, FileItem, QtSignal, Settings } from "./types.js";

// In-browser stand-in for web_bridge.py, used only when no Qt WebChannel
// transport is present (plain `npm run dev` preview). Implements the exact
// DocFlowBridge interface so useDocFlow.ts never branches on which bridge
// it's talking to.

interface DemoFileSeed {
  name: string;
  ext: string;
  size: string;
}

const DEMO_FILES: DemoFileSeed[] = [
  { name: "invoice_batch_q3.pdf", ext: "PDF", size: "2.4 MB" },
  { name: "vendor_contract_v2.docx", ext: "DOCX", size: "340 KB" },
  { name: "scanned_statement_aug.pdf", ext: "PDF", size: "18.6 MB" },
  { name: "quarterly_metrics.xlsx", ext: "XLSX", size: "1.1 MB" },
  { name: "warehouse_receipt.png", ext: "PNG", size: "4.8 MB" },
];

function makeFile(i: number): FileItem {
  const seed = DEMO_FILES[i % DEMO_FILES.length];
  if (!seed) throw new Error("unreachable: index always within DEMO_FILES bounds");
  // Cycling through 5 names for more than 5 demo files repeats a name --
  // the index keeps the path unique even then, since React's key={file.path}
  // (and useFlip's data-flip-key) silently breaks on duplicate paths.
  const dir = i < DEMO_FILES.length ? "Documents" : `Documents/more_${String(i)}`;
  return {
    path: `C:/Users/demo/${dir}/${seed.name}`,
    name: seed.name,
    sizeDisplay: seed.size,
    extensionDisplay: seed.ext,
    status: "ready",
    errorMessage: "",
    selected: true,
    outputPath: "",
    startedAt: null,
    finishedAt: null,
  };
}

class Signal<T> implements QtSignal<T> {
  private handlers: ((value: T) => void)[] = [];
  connect(handler: (value: T) => void): void {
    this.handlers.push(handler);
  }
  emit(value: T): void {
    this.handlers.forEach((h) => {
      h(value);
    });
  }
}

interface DemoState {
  theme: "dark" | "light";
  outputDir: string;
  folderPath: string;
  files: FileItem[];
  filterText: string;
  isConverting: boolean;
  completed: number;
  total: number;
  currentStatusLine: string;
  log: string[];
  settings: Settings;
  needsOutputDir: boolean;
}

export function createDemoBridge(): DocFlowBridge {
  const state: DemoState = {
    theme: "dark",
    outputDir: "C:/Users/demo/Documents/DocFlow Output",
    folderPath: "C:/Users/demo/Documents",
    files: [],
    filterText: "",
    isConverting: false,
    completed: 0,
    total: 0,
    currentStatusLine: "",
    log: [],
    settings: {
      threads: 4,
      imageMode: "off",
      ollamaEndpoint: "http://localhost:11434/v1",
      ollamaModel: "llava",
      enablePlugins: false,
      rememberFolder: true,
      ocrEnabled: true,
      ocrLanguage: "eng",
    },
    needsOutputDir: false,
  };

  const stateChanged = new Signal<string>();
  const push = (): void => {
    stateChanged.emit(JSON.stringify(state));
  };

  const log = (msg: string): void => {
    const ts = new Date().toLocaleTimeString("en-GB");
    state.log = [...state.log, `[${ts}] ${msg}`].slice(-200);
  };

  let convertTimer: ReturnType<typeof setTimeout> | undefined;

  function runDemoConversion(paths: string[]): void {
    state.isConverting = true;
    state.total = paths.length;
    state.completed = 0;
    paths.forEach((p) => {
      const f = state.files.find((x) => x.path === p);
      if (f) {
        f.status = "converting";
        f.startedAt = Date.now();
        f.finishedAt = null;
      }
    });
    log(`Starting: ${String(paths.length)} file(s)`);
    push();

    let idx = 0;
    let batch = 0;
    const totalBatches = 3;

    const tick = (): void => {
      if (idx >= paths.length) {
        state.isConverting = false;
        state.currentStatusLine = "";
        log("All conversions complete");
        push();
        return;
      }
      const path = paths[idx];
      if (path === undefined) return;
      const f = state.files.find((x) => x.path === path);
      batch += 1;
      const start = (batch - 1) * 20 + 1;
      const end = batch * 20;
      state.currentStatusLine = `${f?.name ?? path}: pages ${String(start)}-${String(end)} of 60 (${String(batch)}/${String(totalBatches)} batches, 2 parallel workers)`;
      push();

      if (batch >= totalBatches && f) {
        f.status = "done";
        f.finishedAt = Date.now();
        f.outputPath = f.path.replace(/\.[^.]+$/, ".html");
        state.completed += 1;
        log(`Done: ${f.name} -> ${f.outputPath.split("/").pop() ?? f.outputPath}`);
        idx += 1;
        batch = 0;
      }
      convertTimer = setTimeout(tick, 550);
    };
    convertTimer = setTimeout(tick, 550);
  }

  return {
    stateChanged,
    request_state: (): void => {
      push();
    },
    pick_folder: (): void => {
      state.folderPath = "C:/Users/demo/Documents";
      state.files = Array.from({ length: 7 }, (_, i) => makeFile(i));
      log(`Loaded folder: ${state.folderPath} (${String(state.files.length)} files)`);
      push();
    },
    pick_files: (): void => {
      state.files = [...state.files, makeFile(state.files.length)];
      log("Added 1 file(s)");
      push();
    },
    pick_output_dir: (): void => {
      state.outputDir = "C:/Users/demo/Documents/DocFlow Output";
      state.needsOutputDir = false;
      push();
    },
    start_conversion: (pathsJson: string): void => {
      const paths: string[] = pathsJson
        ? (JSON.parse(pathsJson) as string[])
        : state.files.filter((f) => f.selected).map((f) => f.path);
      if (paths.length && state.outputDir) runDemoConversion(paths);
    },
    convert_single: (path: string): void => {
      if (!state.outputDir) return;
      runDemoConversion([path]);
    },
    stop_all: (): void => {
      clearTimeout(convertTimer);
      state.isConverting = false;
      state.files.forEach((f) => {
        if (f.status === "converting") f.status = "ready";
      });
      log("Stopped all conversions");
      push();
    },
    stop_file: (path: string): void => {
      const f = state.files.find((x) => x.path === path);
      if (f) f.status = "ready";
      log(`Stopped: ${path.split("/").pop() ?? path}`);
      push();
    },
    remove_file: (path: string): void => {
      state.files = state.files.filter((f) => f.path !== path);
      push();
    },
    toggle_select: (path: string, selected: boolean): void => {
      const f = state.files.find((x) => x.path === path);
      if (f) f.selected = selected;
      push();
    },
    select_all: (): void => {
      state.files.forEach((f) => {
        f.selected = true;
      });
      push();
    },
    deselect_all: (): void => {
      state.files.forEach((f) => {
        f.selected = false;
      });
      push();
    },
    set_filter: (text: string): void => {
      state.filterText = text;
      push();
    },
    clear_all: (): void => {
      state.files = [];
      state.folderPath = "";
      state.total = 0;
      state.completed = 0;
      state.currentStatusLine = "";
      log("Cleared all files");
      push();
    },
    open_file: (): void => {
      /* no-op in browser preview */
    },
    open_output_folder: (): void => {
      /* no-op in browser preview */
    },
    toggle_theme: (): void => {
      state.theme = state.theme === "dark" ? "light" : "dark";
      push();
    },
    save_settings: (json: string): void => {
      state.settings = { ...state.settings, ...(JSON.parse(json) as Partial<Settings>) };
      push();
    },
  };
}
