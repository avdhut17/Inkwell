import { test as base, type Page } from '@playwright/test';

interface BackendFixture {
  baseURL: string;
}

// Use the already-running backend at localhost:5000
export const test = base.extend<BackendFixture>({
  baseURL: 'http://localhost:5173',
});

export { expect } from '@playwright/test';