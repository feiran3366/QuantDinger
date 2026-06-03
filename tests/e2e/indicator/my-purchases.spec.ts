// spec: tests/e2e/indicator/my-purchases.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Indicator My Purchases', () => {
  test('My Purchases tab exists in community page tab structure', async ({ loggedInPage, page }) => {
    // 1. Navigate to indicator community page
    await page.goto(appUrl('/indicator-community'))
    await waitForSpinHidden(page)

    // 2. Verify community page loaded
    await expect(page.locator('.indicator-community-page')).toBeVisible()

    // 3. Verify the tabs structure exists
    await expect(page.locator('.ant-tabs')).toBeVisible()

    // 4. Verify purchases tab exists (Chinese: "我的购买")
    const purchasesTab = page.locator('.ant-tabs-tab').filter({ hasText: '我的购买' })
    await expect(purchasesTab.first()).toBeVisible()

    // 5. Verify browse tab exists and is active (Chinese: "浏览")
    const browseTab = page.locator('.ant-tabs-tab').filter({ hasText: '浏览' })
    await expect(browseTab.first()).toBeVisible()

    // 6. Verify filter bar is visible in browse tab
    await expect(page.locator('.filter-bar')).toBeVisible()

    // 7. Click purchases tab to switch view
    await purchasesTab.first().click()
    await page.waitForTimeout(2000)

    // 8. Verify we switched to purchases tab (purchases tab becomes active)
    //    The tab with "我的购买" should now have active class
    const activePurchasesTab = page.locator('.ant-tabs-tab-active').filter({ hasText: '我的购买' })
    await expect(activePurchasesTab).toBeVisible({ timeout: 5000 })
  })
})