import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

/**
 * Proxy /api to the FastAPI dev server. Default 8080 avoids clashing with other local apps on 8000.
 * Override: WEATHER_API_URL=http://127.0.0.1:8000 npm run dev
 */
const backendOrigin =
  process.env.WEATHER_API_URL || "http://127.0.0.1:8080";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: backendOrigin,
        changeOrigin: true,
      },
    },
  },
});
