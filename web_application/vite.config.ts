import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The dev server proxies /api to Core Service, so the browser sees one origin (no CORS in development).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { "/api": process.env.VITE_CORE_SERVICE_URL ?? "http://localhost:8000" },
    fs: { allow: [".."] }, // domain-enum-labels lives next to web_application
  },
});
