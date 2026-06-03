// spec: tests/e2e/indicator/community-load.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Indicator Community', () => {
  test('Page loads with browse/purchases tabs, filter bar, and pagination', async ({ loggedInPage, page }) => {
    // 1. Navigate to indicator community page
    await page.goto(appUrl('/indicator-community'))
    await waitForSpinHidden(page)

    // 2. Verify the page container exists
    await expect(page.locator('.indicator-community-page')).toBeVisible()

    // 3. Verify tabs component exists
    await expect(page.locator('.indicator-community-page .ant-tabs')).toBeVisible()

    // 4. Verify Browse tab is visible and active by default (Chinese: "浏览")
    const browseTab = page.locator('.ant-tabs-tab').filter({ hasText: /浏览|Browse/ })
    await expect(browseTab.first()).toBeVisible()
    await expect(browseTab.first()).toHaveClass(/ant-tabs-tab-active/)

    // 5. Verify Purchases tab exists (Chinese: "我的购买")
    const purchasesTab = page.locator('.ant-tabs-tab').filter({ hasText: /我的购买|My Purchases/ })
    await expect(purchasesTab.first()).toBeVisible()

    // 6. Verify filter bar exists with search, pricing, and sort controls
    const filterBar = page.locator('.filter-bar')
    await expect(filterBar).toBeVisible()

    // 7. Verify search input exists in filter bar
    await expect(filterBar.locator('input.ant-input')).toBeVisible()

    // 8. Verify pricing type select dropdown exists (first select)
    await expect(filterBar.locator('.ant-select').first()).toBeVisible()

    // 9. Verify sort select dropdown exists (second select)
    await expect(filterBar.locator('.ant-select').nth(1)).toBeVisible()

    // 10. Check for indicator cards or empty state
    const cards = page.locator('.indicator-card')
    const cardCount = await cards.count()

    if (cardCount > 0) {
      // Verify card structure: title, description, stats, rating
      const firstCard = cards.first()
      await expect(firstCard.locator('.indicator-title')).toBeVisible()
      await expect(firstCard.locator('.indicator-desc')).toBeVisible()
      await expect(firstCard.locator('.indicator-stats')).toBeVisible()
      await expect(firstCard.locator('.indicator-rating')).toBeVisible()
    } else {
      // Verify empty state
      await expect(page.locator('.ant-empty')).toBeVisible()
    }

    // 11. Verify pagination wrapper exists (only when total > 0)
    const paginationWrap = page.locator('.pagination-wrap')
    if (cardCount > 0) {
      await expect(paginationWrap).toBeVisible()
    }
  })
})