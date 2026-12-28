import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// base: './' -- the built app is loaded from a file:// URL inside
// QWebEngineView (see web_main_window.py), not served from a web root, so
// every asset reference must be relative, never absolute ("/assets/...").
export default defineConfig({
  plugins: [react(), tailwindcss()],
  base: "./",
  build: {
    outDir: "dist",
  },
});
