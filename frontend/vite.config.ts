import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

// In dev, API calls stay relative (/predict, /metrics, ...) and are proxied to the Flask server.
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, ".", "");
  const target = env.DEV_API_TARGET || "http://127.0.0.1:7860";
  const proxied = ["/predict", "/metrics", "/health"];

  return {
    plugins: [react()],
    server: {
      proxy: Object.fromEntries(proxied.map((path) => [path, { target, changeOrigin: true }])),
    },
    build: {
      outDir: "dist",
      sourcemap: false,
    },
  };
});
