import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  base: "/agent-08/",
  plugins: [react()],
  server: {
    host: true,
    port: 5173,
    // Docker Desktop on Windows doesn't reliably propagate bind-mount file
    // change events to the container's native fs watcher, so edits can
    // silently fail to trigger HMR/reload. Polling is slightly more CPU but
    // guarantees changes are picked up.
    watch: {
      usePolling: true,
      interval: 300,
    },
  },
  preview: {
    host: true,
    allowedHosts: true,
    port: 3000,
  },
});
