import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const backend = env.VITE_BACKEND || "http://localhost:8000";
  return {
    plugins: [react()],
    server: {
      host: true,
      proxy: {
        "/casos": backend,
        "/triagem": backend,
        "/ws": { target: backend, ws: true },
      },
    },
  };
});
