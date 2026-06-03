// spec: tests/e2e/indicator/ide-create.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Indicator IDE Create', () => {
  test('IDE page structure and sidebar with new indicator button', async ({ loggedInPage, page }) => {
    // 1. Navigate to indicator IDE page
    await page.goto(appUrl('/indicator-ide'))
    await waitForSpinHidden(page)

    // 2. Wait for IDE page to load
    await expect(page.locator('.indicator-ide-page')).toBeVisible()

    // 3. Verify sidebar structure
    await expect(page.locator('.ide-sidebar')).toBeVisible()
    await expect(page.locator('.sidebar-header')).toBeVisible()

    // 4. Verify "New Indicator" button exists in sidebar header
    const newBtn = page.locator('.sidebar-header .ant-btn-primary')
    await expect(newBtn).toBeVisible()
    const btnText = await newBtn.textContent()
    expect(btnText).toContain('新建指标')

    // 5. Verify sidebar header title exists
    const headerTitle = page.locator('.sidebar-header h3')
    await expect(headerTitle).toBeVisible()

    // 6. Verify ide-main section exists
    await expect(page.locator('.ide-main')).toBeVisible()

    // 7. Verify sidebar shows indicator list or empty state
    const hasIndicatorList = await page.locator('.indicator-list').isVisible().catch(() => false)
    const hasEmpty = await page.locator('.ide-sidebar .ant-empty').isVisible().catch(() => false)
    expect(hasIndicatorList || hasEmpty).toBe(true)

    // 8. If indicator list exists, verify items render
    if (hasIndicatorList) {
      const indicatorItems = page.locator('.indicator-item')
      const itemCount = await indicatorItems.count()
      expect(itemCount).toBeGreaterThan(0)
      await expect(indicatorItems.first()).toBeVisible()
    }
  })
})