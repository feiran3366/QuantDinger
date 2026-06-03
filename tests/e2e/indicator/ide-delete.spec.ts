// spec: tests/e2e/indicator/ide-delete.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Indicator IDE Delete', () => {
  test('IDE page sidebar shows indicators or empty state; new indicator button present', async ({ loggedInPage, page }) => {
    // 1. Navigate to indicator IDE page
    await page.goto(appUrl('/indicator-ide'))
    await waitForSpinHidden(page)

    // 2. Verify IDE page structure
    await expect(page.locator('.indicator-ide-page')).toBeVisible()

    // 3. Verify sidebar structure exists
    await expect(page.locator('.ide-sidebar')).toBeVisible()

    // 4. Check indicator items — may be empty or populated
    const indicatorItems = page.locator('.indicator-item')
    const itemCount = await indicatorItems.count()

    if (itemCount > 0) {
      // Verify indicator list is visible
      await expect(page.locator('.indicator-list')).toBeVisible()
      // Verify first indicator item renders correctly
      await expect(indicatorItems.first()).toBeVisible()
    } else {
      // Empty state — verify ant-empty in sidebar
      const sidebarEmpty = page.locator('.ide-sidebar .ant-empty')
      await expect(sidebarEmpty).toBeVisible()
    }

    // 5. Verify "New Indicator" button is always present
    const newBtn = page.locator('.sidebar-header .ant-btn-primary')
    await expect(newBtn).toBeVisible()
  })
})