import { defineConfig, devices } from '@playwright/test';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

export default defineConfig({
  testDir: './tests/e2e',
  // Specs seed/delete shared backend state (one local DB), so they must
  // run serially — parallel workers corrupt each other's fixtures.
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: 1,
  reporter: 'html',
  use: {
    baseURL: 'http://localhost:5173',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
  ],
  webServer: [
    {
      // Deterministic Ollama stand-in: real CPU inference of a multi-GB
      // local model is far too slow/flaky for browser tests.
      command: 'python tests/e2e/stub-ollama.py 11435',
      url: 'http://127.0.0.1:11435/api/tags',
      reuseExistingServer: !process.env.CI,
      timeout: 30000,
    },
    {
      command: 'python -m uvicorn app.main:app --host 127.0.0.1 --port 5000',
      url: 'http://127.0.0.1:5000/api/health',
      reuseExistingServer: !process.env.CI,
      timeout: 120000,
      cwd: '../backend',
      env: {
        OLLAMA_HOST: 'http://127.0.0.1:11435',
        // Never run against the user's real journal DB: the suite wipes and
        // re-seeds messages. Use a throwaway database in the temp dir.
        DATABASE_URL: `sqlite:///${join(tmpdir(), 'inkwell-e2e.db')}`,
      },
    },
    {
      command: 'npm run dev',
      url: 'http://localhost:5173',
      reuseExistingServer: !process.env.CI,
      timeout: 120000,
    },
  ],
});