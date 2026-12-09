import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In production Nginx serves dist/ and proxies /api/. The dev proxy below only
// mirrors that for `npm run dev` on a laptop (backend on 127.0.0.1:8000).
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
  build: { sourcemap: false },
});
