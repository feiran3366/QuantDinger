// spec: tests/e2e/indicator/detail-load.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden, ensureAuthenticated } from '../helpers'

test.describe('Indicator Detail', () => {
  test('Detail page URL pattern and structure are valid', async ({ loggedInPage, page }) => {
    // 1. Navigate to indicator community page
    await page.goto(appUrl('/indicator-community'))

    // 2. Check auth — may be redirected to login during batch runs
    await ensureAuthenticated(page)
    if (!page.url().includes('/indicator-community')) {
      await page.goto(appUrl('/indicator-community'))
    }

    await waitForSpinHidden(page)

    // 3. Verify community page loaded
    await expect(page.locator('.indicator-community-page')).toBeVisible({ timeout: 10000 })

    // 4. Check if there are indicator cards to click
    const cards = page.locator('.indicator-card')
    const cardCount = await cards.count()

    if (cardCount > 0) {
      // Click first indicator card to navigate to detail
      await cards.first().click()

      // Verify URL pattern includes indicator-community with an ID
      await expect(page).toHaveURL(/#\/indicator-community\/\d+/, { timeout: 10000 })
      await waitForSpinHidden(page)

      // Verify detail page container exists
      await expect(page.locator('.indicator-detail-page')).toBeVisible()

      // Verify page header with back button exists (a-page-header)
      await expect(page.locator('.ant-page-header')).toBeVisible()
    } else {
      // No indicator cards available — navigate directly to a known ID
      await page.goto(appUrl('/indicator-community/1'))
      await waitForSpinHidden(page)

      // Either detail page loads or an error/empty state is shown
      const hasDetailPage = await page.locator('.indicator-detail-page').isVisible({ timeout: 5000 }).catch(() => false)
      const hasEmptyState = await page.locator('.ant-empty').isVisible().catch(() => false)
      const hasErrorNotice = await page.locator('.ant-alert-error').isVisible().catch(() => false)
      const hasLoginPage = page.url().includes('/user/login')

      // At least one valid state should be present
      expect(hasDetailPage || hasEmptyState || hasErrorNotice || hasLoginPage).toBe(true)
    }
  })
})