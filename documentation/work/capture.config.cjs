const { defineConfig } = require('../../frontend/node_modules/@playwright/test');
const { resolve } = require('node:path');
const { randomUUID } = require('node:crypto');
const root = resolve(__dirname, '../..');
module.exports = defineConfig({
  testDir: __dirname,
  testMatch: 'capture.spec.cjs',
  outputDir: resolve(__dirname, 'capture-results'),
  workers: 1,
  timeout: 45000,
  reporter: 'line',
  use: { baseURL: 'http://127.0.0.1:5180', headless: true, viewport: { width: 1440, height: 1000 }, timezoneId: 'Asia/Kathmandu' },
  webServer: [
    {
      command: '"' + resolve(root, '.venv/Scripts/python.exe') + '" -B -m uvicorn api:app --host 127.0.0.1 --port 8001',
      cwd: root,
      url: 'http://127.0.0.1:8001/api/health',
      env: { WORKBLOOM_DB: resolve(__dirname, 'capture-' + randomUUID() + '.sqlite3') },
      timeout: 60000,
    },
    {
      command: 'npm run dev -- --port 5180',
      cwd: resolve(root, 'frontend'),
      url: 'http://127.0.0.1:5180',
      env: { VITE_API_BASE_URL: 'http://127.0.0.1:8001' },
      timeout: 30000,
    },
  ],
});
