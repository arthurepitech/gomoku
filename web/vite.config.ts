import { resolve } from "node:path";
import { defineConfig } from "vitest/config";
import { thirdPartyPlugin } from "./scripts/third-party.ts";

export default defineConfig({
  base: "./",
  build: {
    target: "es2022",
    sourcemap: false,
    rollupOptions: {
      input: {
        main: resolve(import.meta.dirname, "index.html"),
        thirdParty: resolve(import.meta.dirname, "third-party.html"),
      },
    },
  },
  worker: {
    format: "es",
  },
  plugins: [thirdPartyPlugin()],
  test: {
    include: ["tests/unit/**/*.test.ts", "tests/integration/**/*.test.ts"],
    environment: "node",
    testTimeout: 15000,
  },
});
