// "Ink spread" theme toggle: a circular reveal expanding from the click
// point, via the View Transitions API. Falls back to an instant switch on
// engines that don't support it (older Chromium) -- no visible break either way.

export function animateThemeToggle(x: number, y: number, apply: () => void): void {
  if (!("startViewTransition" in document)) {
    apply();
    return;
  }

  const transition = document.startViewTransition(apply);
  void transition.ready.then(() => {
    const endRadius = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y));
    document.documentElement.animate(
      {
        clipPath: [`circle(0px at ${String(x)}px ${String(y)}px)`, `circle(${String(endRadius)}px at ${String(x)}px ${String(y)}px)`],
      },
      { duration: 600, easing: "ease-in-out", pseudoElement: "::view-transition-new(root)" },
    );
  });
}
