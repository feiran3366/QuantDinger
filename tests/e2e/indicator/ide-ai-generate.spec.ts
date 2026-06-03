// spec: tests/e2e/indicator/ide-ai-generate.spec.ts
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

test.describe('Indicator IDE AI Generate', () => {
  test('IDE page has sidebar with new indicator button', async ({ loggedInPage, page }) => {
    // 1. Navigate to indicator IDE page
    await page.goto(appUrl('/indicator-ide'))

    // 2. Check auth — may be redirected to login during batch runs
    await ensureAuthenticated(page)
    if (!page.url().includes('/indicator-ide')) {
      await page.goto(appUrl('/indicator-ide'))
    }

    await safeWaitForSpin(page)

    // 3. Verify IDE page structure
    await expect(page.locator('.indicator-ide-page')).toBeVisible({ timeout: 15000 })

    // 4. Verify sidebar structure
    await expect(page.locator('.ide-sidebar')).toBeVisible()
    await expect(page.locator('.sidebar-header')).toBeVisible()

    // 5. Verify "New Indicator" button exists
    await expect(page.locator('.sidebar-header .ant-btn-primary')).toBeVisible()

    // 6. Verify ide-main section exists
    await expect(page.locator('.ide-main')).toBeVisible()

    // 7. Verify either indicator list or empty state in sidebar
    const hasIndicatorList = await page.locator('.indicator-list').isVisible().catch(() => false)
    const hasEmpty = await page.locator('.ide-sidebar .ant-empty').isVisible().catch(() => false)
    expect(hasIndicatorList || hasEmpty).toBe(true)

    // 8. Verify main area shows empty state when no indicator selected
    const mainEmpty = page.locator('.ide-main .ant-empty')
    await expect(mainEmpty).toBeVisible()
  })
})