// Shared shape of the state the Python bridge (web_bridge.py) emits as one
// JSON blob on every `stateChanged` signal. Keep in lockstep with
// Bridge._state_payload in web_bridge.py -- this file is the TS side of
// that one contract.

export type FileStatus = "ready" | "converting" | "done" | "error";

export interface FileItem {
  path: string;
  name: string;
  sizeDisplay: string;
  extensionDisplay: string;
  status: FileStatus;
  errorMessage: string;
  selected: boolean;
  outputPath: string;
  startedAt: number | null;
  finishedAt: number | null;
}

export type ImageMode = "off" | "ollama";

export interface Settings {
  threads: number;
  imageMode: ImageMode;
  ollamaEndpoint: string;
  ollamaModel: string;
  enablePlugins: boolean;
  rememberFolder: boolean;
  ocrEnabled: boolean;
  ocrLanguage: string;
}

export interface DocFlowState {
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

export const EMPTY_STATE: DocFlowState = {
  theme: "dark",
  outputDir: "",
  folderPath: "",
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

// One-directional Qt-style signal: subscribe with .connect(handler).
export interface QtSignal<T> {
  connect: (handler: (value: T) => void) => void;
}

// The bridge surface both the real Qt WebChannel object (web_bridge.py) and
// demoBridge.ts implement identically, so useDocFlow.ts never branches on
// which one it's talking to.
export interface DocFlowBridge {
  stateChanged: QtSignal<string>;
  request_state: () => void;
  pick_folder: () => void;
  pick_files: () => void;
  pick_output_dir: () => void;
  start_conversion: (pathsJson: string) => void;
  convert_single: (path: string) => void;
  stop_all: () => void;
  stop_file: (path: string) => void;
  remove_file: (path: string) => void;
  toggle_select: (path: string, selected: boolean) => void;
  select_all: () => void;
  deselect_all: () => void;
  set_filter: (text: string) => void;
  clear_all: () => void;
  open_file: (path: string) => void;
  open_output_folder: () => void;
  toggle_theme: () => void;
  save_settings: (json: string) => void;
}

export interface DocFlowActions {
  pickFolder: () => void;
  pickFiles: () => void;
  pickOutputDir: () => void;
  startConversion: (paths?: string[]) => void;
  convertSingle: (path: string) => void;
  stopAll: () => void;
  stopFile: (path: string) => void;
  removeFile: (path: string) => void;
  toggleSelect: (path: string, selected: boolean) => void;
  selectAll: () => void;
  deselectAll: () => void;
  setFilter: (text: string) => void;
  clearAll: () => void;
  openFile: (path: string) => void;
  openOutputFolder: () => void;
  toggleTheme: () => void;
  saveSettings: (patch: Partial<Settings>) => void;
}

// Qt injects this global when the page is hosted in a QWebEngineView.
declare global {
  interface Window {
    qt?: { webChannelTransport?: unknown };
  }
}
