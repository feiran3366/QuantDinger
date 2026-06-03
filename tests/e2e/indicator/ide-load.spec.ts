// spec: tests/e2e/indicator/ide-load.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Indicator IDE Load', () => {
  test('IDE page loads with sidebar, indicator list, and main area', async ({ loggedInPage, page }) => {
    // 1. Navigate to indicator IDE page
    await page.goto(appUrl('/indicator-ide'))
    await waitForSpinHidden(page)

    // 2. Verify IDE page container exists
    await expect(page.locator('.indicator-ide-page')).toBeVisible()

    // 3. Verify sidebar exists
    await expect(page.locator('.ide-sidebar')).toBeVisible()

    // 4. Verify sidebar header with title exists
    const sidebarHeader = page.locator('.sidebar-header')
    await expect(sidebarHeader).toBeVisible()
    await expect(sidebarHeader.locator('h3')).toBeVisible()

    // 5. Verify "New Indicator" button exists in sidebar header
    await expect(sidebarHeader.locator('.ant-btn-primary')).toBeVisible()

    // 6. Verify indicator list container or empty state exists
    const indicatorItems = page.locator('.indicator-item')
    const itemCount = await indicatorItems.count()

    if (itemCount > 0) {
      // Verify first indicator item has name and time
      const firstItem = indicatorItems.first()
      await expect(firstItem.locator('.item-name')).toBeVisible()
      await expect(firstItem.locator('.item-time')).toBeVisible()

      // Verify first item has active class (selected by default)
      await expect(firstItem).toHaveClass(/active/)
    } else {
      // Verify empty state placeholder exists
      await expect(page.locator('.ide-sidebar .ant-empty')).toBeVisible()
    }

    // 7. Verify main editor area exists
    await expect(page.locator('.ide-main')).toBeVisible()
  })
})