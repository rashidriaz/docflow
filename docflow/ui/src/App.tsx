import type { JSX } from "react";
import { useEffect, useState } from "react";
import { Header } from "./components/Header.js";
import { DestinationBar, FileIntake } from "./components/Workspace.js";
import { ActionBar } from "./components/ActionBar.js";
import { LogDrawer, SettingsSheet, WelcomeOverlay } from "./components/Overlays.js";
import { useDocFlow } from "./useDocFlow.js";

export function App(): JSX.Element {
  const { state, actions, ready } = useDocFlow();
  const [settingsOpen, setSettingsOpen] = useState(false);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", state.theme);
  }, [state.theme]);

  if (!ready || !actions) {
    return <div className="app-root" />;
  }

  // Only files still awaiting conversion count toward "selected": a done/
  // converting file stays checked in the UI, but re-queuing it on Convert
  // would be a no-op (or a duplicate run), so it shouldn't re-enable the button.
  const selectedCount = state.files.filter(
    (f) => f.selected && f.status !== "done" && f.status !== "converting",
  ).length;
  const canConvert = selectedCount > 0 && Boolean(state.outputDir) && !state.isConverting;

  return (
    <div className="app-root">
      <Header
        theme={state.theme}
        onToggleTheme={actions.toggleTheme}
        onOpenSettings={() => {
          setSettingsOpen(true);
        }}
      />

      <div className="main-area">
        <DestinationBar
          outputDir={state.outputDir}
          onChange={actions.pickOutputDir}
          onOpen={actions.openOutputFolder}
        />

        <FileIntake
          folderPath={state.folderPath}
          files={state.files}
          filterText={state.filterText}
          isConverting={state.isConverting}
          onPickFolder={actions.pickFolder}
          onPickFiles={actions.pickFiles}
          onChangeSource={actions.pickFolder}
          onFilterChange={actions.setFilter}
          onSelectAll={actions.selectAll}
          onDeselectAll={actions.deselectAll}
          onToggleSelect={actions.toggleSelect}
          onConvertSingle={actions.convertSingle}
          onStopFile={actions.stopFile}
          onOpenFile={actions.openFile}
          onRemoveFile={actions.removeFile}
        />

        <ActionBar
          completed={state.completed}
          total={state.total}
          isConverting={state.isConverting}
          currentStatusLine={state.currentStatusLine}
          hasFiles={state.files.length > 0}
          canConvert={canConvert}
          selectedCount={selectedCount}
          onClearAll={actions.clearAll}
          onStopAll={actions.stopAll}
          onConvert={() => {
            actions.startConversion();
          }}
        />
      </div>

      <LogDrawer lines={state.log} />

      {settingsOpen && (
        <SettingsSheet
          settings={state.settings}
          onSave={actions.saveSettings}
          onClose={() => {
            setSettingsOpen(false);
          }}
        />
      )}

      {state.needsOutputDir && <WelcomeOverlay onPickOutputDir={actions.pickOutputDir} />}
    </div>
  );
}
