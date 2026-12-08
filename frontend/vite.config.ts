import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
export default defineConfig({
  envDir: "..",
  plugins: [react()],
  optimizeDeps: { include: ["three", "three/addons/loaders/GLTFLoader.js"] },
  build: {
    rollupOptions: {
      output: {
        // Keep reviewed photo fingerprints out of the main application chunk.
        manualChunks(id) {
          if (id.endsWith("/src/lib/imageOrientation.json"))
            return "shoe-photo-directions";
        },
      },
    },
  },
  server: {
    port: 5173,
    strictPort: true,
    headers: {
      "X-Content-Type-Options": "nosniff",
      "X-Frame-Options": "DENY",
      "Referrer-Policy": "strict-origin-when-cross-origin",
      "Permissions-Policy":
        "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
    },
    proxy: {
      "/api": {
        target: process.env.API_PROXY_TARGET || "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    include: ["src/**/*.test.{ts,tsx}"],
    css: false,
  },
});
