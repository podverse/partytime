import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

const rootDir = path.dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  resolve: {
    alias: {
      he: path.join(rootDir, ".jest/he.js"),
    },
  },
  test: {
    dir: path.join(rootDir, "src"),
    environment: "node",
    globals: true,
    globalSetup: ["./scripts/jest/bundle-he.js"],
    include: ["**/*.test.ts"],
    testTimeout: 10_000,
  },
});
