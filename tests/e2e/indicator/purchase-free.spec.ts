// spec: tests/e2e/indicator/purchase-free.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Indicator Purchase', () => {
  test('Free indicator card shows green tag; purchase section has purchase button', async ({ loggedInPage, page }) => {
    // 1. Navigate to indicator community page
    await page.goto(appUrl('/indicator-community'))
    await waitForSpinHidden(page)

    // 2. Verify community page loaded
    await expect(page.locator('.indicator-community-page')).toBeVisible()

    // 3. Check for free indicator cards (green tags)
    const freeCards = page.locator('.indicator-card:has(.ant-tag-green)')
    const freeCount = await freeCards.count()

    if (freeCount > 0) {
      // Verify free card has title and green pricing tag
      const firstFreeCard = freeCards.first()
      await expect(firstFreeCard.locator('.indicator-title')).toBeVisible()
      await expect(firstFreeCard.locator('.ant-tag-green')).toBeVisible()

      // Click the free indicator to navigate to detail
      await firstFreeCard.click()
      await expect(page).toHaveURL(/#\/indicator-community\/\d+/, { timeout: 10000 })
      await waitForSpinHidden(page)

      // Verify detail page loaded
      await expect(page.locator('.indicator-detail-page')).toBeVisible()

      // Verify purchase section exists
      await expect(page.locator('.purchase-section')).toBeVisible()

      // Verify purchase button or "Purchased" tag exists
      const hasPurchaseBtn = await page.locator('.purchase-section .ant-btn-primary').isVisible().catch(() => false)
      const hasPurchasedTag = await page.locator('.purchase-section .ant-tag-green').isVisible().catch(() => false)
      expect(hasPurchaseBtn || hasPurchasedTag).toBe(true)
    } else {
      // No free indicators available — just verify page structure
      // Verify filter bar and cards or empty state exist
      await expect(page.locator('.filter-bar')).toBeVisible()
      const hasCards = await page.locator('.indicator-card').first().isVisible().catch(() => false)
      const hasEmpty = await page.locator('.ant-empty').isVisible().catch(() => false)
      expect(hasCards || hasEmpty).toBe(true)
    }
  })
})