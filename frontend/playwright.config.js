import { defineConfig, devices } from "@playwright/test";
import { randomUUID } from "node:crypto";
import { existsSync } from "node:fs";
import { resolve } from "node:path";

const windowsPython = resolve("..", ".venv", "Scripts", "python.exe");
const python = existsSync(windowsPython)
  ? windowsPython
  : resolve("..", ".venv", "bin", "python");
const testDatabase = resolve("..", "data", "tests", "browser-" + randomUUID() + ".sqlite3");
export default defineConfig({
  testDir: "./tests",
  workers: 2,
  timeout: 45000,
  use: { baseURL: "http://127.0.0.1:5180", headless: true },
  webServer: [
    {
      command:
        '"' +
        python +
        '" -B -m uvicorn api:app --app-dir .. --host 127.0.0.1 --port 8001',
      url: "http://127.0.0.1:8001/api/health",
      env: { WORKBLOOM_DB: testDatabase },
      timeout: 60000,
    },
    {
      command: "npm run dev -- --port 5180",
      url: "http://127.0.0.1:5180",
      env: { VITE_API_BASE_URL: "http://127.0.0.1:8001" },
      timeout: 30000,
    },
  ],
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    {
      name: "mobile",
      use: { ...devices["iPhone 13"], defaultBrowserType: "chromium" },
    },
  ],
});
