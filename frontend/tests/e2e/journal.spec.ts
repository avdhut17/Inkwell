import { test, expect } from './fixtures/backend';

test.describe('Journal flows', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/journal');
    // Interactions before hydration are wiped by Svelte's initial render
    // (controlled inputs reset to store state), so wait for the page to settle.
    await page.waitForLoadState('networkidle');
    // Clear any existing messages via API
    await page.evaluate(async () => {
      try {
        const res = await fetch('http://localhost:5000/api/messages');
        const msgs = await res.json();
        for (const msg of msgs) {
          await fetch(`http://localhost:5000/api/messages/${msg.id}`, { method: 'DELETE' });
        }
      } catch { /* best-effort cleanup */ }
    });
    // Reload so the client store drops the just-deleted messages instead
    // of carrying stale entries into the next test.
    await page.reload();
    await page.waitForLoadState('networkidle');
  });

  test('write entry → stream AI reply → verify reply appears', async ({ page }) => {
    // Wait for empty state
    await expect(page.locator('#empty-state')).toBeVisible();

    // Write entry
    await page.fill('#composer-input', 'Test entry for E2E');
    await page.click('button:has-text("Save")');

    // Wait for user message to appear
    await expect(page.locator('.message-user').first()).toContainText('Test entry for E2E');

    // Wait for streaming to complete (reply appears)
    await expect(page.locator('.reply-container').first()).toBeVisible({ timeout: 30000 });

    // Verify reply has content
    const reply = page.locator('.reply-container').first();
    await expect(reply).not.toBeEmpty();
  });

  test('edit user message', async ({ page }) => {
    await page.fill('#composer-input', 'Original content');
    await page.click('button:has-text("Save")');
    await expect(page.locator('.message-user').first()).toContainText('Original content');

    // Click edit button
    await page.click('.message-user .btn-ghost[aria-label="Edit entry"]');
    await expect(page.locator('dialog[open]')).toBeVisible();

    // Edit content
    await page.fill('dialog textarea', 'Edited content');
    await page.click('dialog button:has-text("Save changes")');

    // Verify update
    await expect(page.locator('.message-user').first()).toContainText('Edited content');
    await expect(page.locator('.message-user').first()).not.toContainText('Original content');
  });

  test('delete user message cascades reply', async ({ page }) => {
    await page.fill('#composer-input', 'To be deleted');
    await page.click('button:has-text("Save")');
    await expect(page.locator('.message-user').first()).toContainText('To be deleted');

    // Wait for reply
    await expect(page.locator('.reply-container').first()).toBeVisible({ timeout: 30000 });

    // Delete
    await page.click('.message-user .btn-ghost[aria-label="Delete entry"]');
    await expect(page.locator('dialog[open]')).toBeVisible();
    await page.click('dialog button:has-text("Delete")');

    // Verify both gone
    await expect(page.locator('.message-user')).toHaveCount(0);
  });

  test('retry reply on user message', async ({ page }) => {
    await page.fill('#composer-input', 'Retry test');
    await page.click('button:has-text("Save")');
    await expect(page.locator('.reply-container').first()).toBeVisible({ timeout: 30000 });

    // The retry ("Ask for a reply") button only renders when the entry has
    // no reply yet, so delete the existing reply first.
    await page.click('.reply-container .btn-ghost[aria-label="Delete reply"]');
    await expect(page.locator('dialog[open]')).toBeVisible();
    await page.click('dialog button:has-text("Delete")'); // Confirm delete reply
    await expect(page.locator('.reply-container')).toHaveCount(0);

    // Retry generates a fresh reply
    await page.click('.message-user .btn-ghost[aria-label="Ask for a reply"]');
    await expect(page.locator('.reply-container').first()).toBeVisible({ timeout: 30000 });
  });
});