import { test, expect } from './fixtures/backend';

test.describe('Theme toggle', () => {
  test('toggles between light and dark', async ({ page }) => {
    await page.goto('/journal');
    await page.waitForLoadState('networkidle');
    
    // Check initial theme (default dark)
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
    
    // Toggle to light
    await page.click('button[aria-label="Toggle theme"]');
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
    
    // Toggle back to dark
    await page.click('button[aria-label="Toggle theme"]');
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  });

  test('persists theme across reload', async ({ page }) => {
    await page.goto('/journal');
    await page.waitForLoadState('networkidle');
    await page.click('button[aria-label="Toggle theme"]');
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
    
    await page.reload();
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  });
});