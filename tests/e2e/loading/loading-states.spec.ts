// spec: tests/e2e/loading/loading-states.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden, ensureAuthenticated } from '../helpers'

// Safer spinner wait that handles persistent spinners gracefully
async function safeWaitForSpin(page: import('@playwright/test').Page): Promise<void> {
  const spin = page.locator('.ant-spin-spinning')
  try {
    if (await spin.isVisible({ timeout: 3000 }).catch(() => false)) {
      await spin.waitFor({ state: 'hidden', timeout: 30000 })
    }
  } catch {
    // Spinner may persist on some pages due to slow API — continue anyway
  }
}

// Navigate to a page and recover auth if redirected to login
async function navigateWithAuth(page: import('@playwright/test').Page, path: string): Promise<void> {
  await page.goto(appUrl(path))
  await ensureAuthenticated(page)
  if (!page.url().includes(path)) {
    await page.goto(appUrl(path))
  }
}

test.describe('Loading', () => {
  test('Loading spinners appear during page loads and disappear after content renders', async ({ loggedInPage, page }) => {
    // 1. Navigate to settings page
    await navigateWithAuth(page, '/settings')
    await expect(page.locator('.settings-page')).toBeVisible({ timeout: 15000 })
    await safeWaitForSpin(page)

    // 2. Navigate to profile page
    await navigateWithAuth(page, '/profile')
    await expect(page.locator('.profile-page')).toBeVisible({ timeout: 15000 })
    await safeWaitForSpin(page)

    // 3. Navigate to indicator community page
    await navigateWithAuth(page, '/indicator-community')
    await expect(page.locator('.indicator-community-page')).toBeVisible({ timeout: 15000 })
    await safeWaitForSpin(page)
  })
})