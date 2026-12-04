import { defineConfig } from "vite";
import basicSsl from "@vitejs/plugin-basic-ssl";

export default defineConfig(({ mode }) => {
  const useHttps = mode === "https" || process.env.VITE_HTTPS === "true";
  const backendTarget = process.env.VITE_BACKEND_PROXY || "http://127.0.0.1:8000";

  return {
    plugins: useHttps ? [basicSsl()] : [],
    server: {
      host: true,
      port: 5173,
      proxy: {
        "/api": {
          target: backendTarget,
          changeOrigin: true,
        },
        "/health": {
          target: backendTarget,
          changeOrigin: true,
        },
        "/ws": {
          target: backendTarget.replace(/^http/, "ws"),
          ws: true,
          changeOrigin: true,
        },
      },
    },
  };
});
