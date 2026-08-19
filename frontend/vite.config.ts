import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8787",
        changeOrigin: true,
        configure(proxy) {
          proxy.on("error", (err, _req, res) => {
            const socket = res as { writeHead?: (code: number, headers: object) => void; end?: (body: string) => void };
            if (socket.writeHead && socket.end) {
              socket.writeHead(503, { "Content-Type": "application/json" });
              socket.end(JSON.stringify({ error: true, title: "ה-API לא רץ", message: "הממשק חי, אבל שרת 8787 כבוי. הריצו run-autoscope.bat או uvicorn על פורט 8787." }));
            }
            if (!String(err.message || "").includes("ECONNREFUSED")) {
              console.error("[vite proxy]", err.message);
            }
          });
        },
      },
    },
  },
});
