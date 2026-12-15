import { test as base, type Page } from '@playwright/test';

interface BackendFixture {
  baseURL: string;
}

// Backend and stub Ollama are started by playwright's webServer (see playwright.config.ts).
export const test = base.extend<BackendFixture>({
  baseURL: 'http://localhost:5173',
});

export { expect } from '@playwright/test';