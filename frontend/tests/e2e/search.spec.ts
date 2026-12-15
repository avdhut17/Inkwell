import { test, expect } from './fixtures/backend';

test.describe('Search', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/journal');
    // Clear and seed via backend API
    await page.evaluate(async () => {
      try {
        const res = await fetch('http://localhost:5000/api/messages');
        const msgs = await res.json();
        for (const msg of msgs) {
          await fetch(`http://localhost:5000/api/messages/${msg.id}`, { method: 'DELETE' });
        }
      } catch { /* best-effort cleanup */ }
    });
    
    // Create test entries via backend API
    await page.evaluate(async () => {
      await fetch('http://localhost:5000/api/messages', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ role: 'user', content: 'Work meeting was stressful' }) });
      await fetch('http://localhost:5000/api/messages', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ role: 'user', content: 'Good sleep last night' }) });
      await fetch('http://localhost:5000/api/messages', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ role: 'user', content: 'Work project deadline' }) });
    });
    await page.reload();
    await page.waitForLoadState('networkidle');
  });

  test('filters entries by query', async ({ page }) => {
    await page.fill('#search-input', 'work');
    await expect(page.locator('.message-user')).toHaveCount(2);
    await expect(page.locator('.message-user').first()).toContainText('Work');
  });

  test('shows all entries when search cleared', async ({ page }) => {
    await page.fill('#search-input', 'work');
    await expect(page.locator('.message-user')).toHaveCount(2);
    await page.fill('#search-input', '');
    await expect(page.locator('.message-user')).toHaveCount(3);
  });

  test('shows no results for non-matching query', async ({ page }) => {
    await page.fill('#search-input', 'xyz123');
    await expect(page.locator('.message-user')).toHaveCount(0);
  });
});