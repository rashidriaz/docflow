import type { JSX } from "react";
import type { MouseEvent } from "react";

import { SunIcon, MoonIcon, GearIcon } from "../icons.js";
import { Logo } from "./Logo.js";
import { useSpotlight, spotlightClasses } from "../useSpotlight.js";
import { animateThemeToggle } from "../viewTransition.js";

interface HeaderProps {
  theme: "dark" | "light";
  onToggleTheme: () => void;
  onOpenSettings: () => void;
}

const ICON_BTN =
  `btn btn-icon ${spotlightClasses(60)} transition-transform duration-150 ` +
  "hover:scale-105 active:scale-90";

export function Header({ theme, onToggleTheme, onOpenSettings }: HeaderProps): JSX.Element {
  const onSpot = useSpotlight();
  const handleThemeToggle = (e: MouseEvent<HTMLButtonElement>): void => {
    // The real theme flip round-trips through the Python bridge, so it
    // can't drive the View Transition's DOM-mutation callback directly (the
    // API needs the mutation to happen synchronously inside it). Flip the
    // attribute here for the animation, then fire the bridge action to
    // persist it -- App's own effect re-applies the same value harmlessly
    // once state catches up.
    animateThemeToggle(e.clientX, e.clientY, () => {
      document.documentElement.setAttribute("data-theme", theme === "dark" ? "light" : "dark");
      onToggleTheme();
    });
  };
  return (
    <header className="header">
      <Logo className="transition-transform duration-300 hover:rotate-6 hover:scale-110" />
      <div className="header-title">DocFlow</div>
      <div className="header-spacer" />
      <button
        className={ICON_BTN}
        onMouseMove={onSpot}
        onClick={handleThemeToggle}
        title="Toggle theme"
        aria-label="Toggle theme"
      >
        <span className="relative z-10 transition-transform duration-300">
          {theme === "dark" ? <SunIcon /> : <MoonIcon />}
        </span>
      </button>
      <button
        className={ICON_BTN}
        onMouseMove={onSpot}
        onClick={onOpenSettings}
        title="Settings"
        aria-label="Settings"
      >
        <span className="relative z-10 transition-transform duration-300 hover:rotate-45 inline-block">
          <GearIcon />
        </span>
      </button>
    </header>
  );
}
