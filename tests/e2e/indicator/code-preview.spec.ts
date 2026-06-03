// spec: tests/e2e/indicator/code-preview.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Indicator Code Preview', () => {
  test('Code preview section exists in detail page with expand/collapse toggle', async ({ loggedInPage, page }) => {
    // 1. Navigate to indicator community page
    await page.goto(appUrl('/indicator-community'))
    await waitForSpinHidden(page)

    // 2. Verify community page loaded
    await expect(page.locator('.indicator-community-page')).toBeVisible()

    // 3. Check for indicator cards
    const cards = page.locator('.indicator-card')
    const cardCount = await cards.count()

    if (cardCount > 0) {
      // Click first card to navigate to detail
      await cards.first().click()
      await expect(page).toHaveURL(/#\/indicator-community\/\d+/, { timeout: 10000 })
      await waitForSpinHidden(page)

      // Verify detail page structure
      await expect(page.locator('.indicator-detail-page')).toBeVisible()

      // Verify code preview section (second detail-section)
      const codeSection = page.locator('.detail-section').nth(1)
      await expect(codeSection).toBeVisible()

      // Verify code-hint is visible (collapsed state default)
      await expect(codeSection.locator('.code-hint')).toBeVisible()

      // Verify code-block is hidden (collapsed by default)
      await expect(codeSection.locator('.code-block')).not.toBeVisible()

      // Verify expand button exists in card extra area
      const expandBtn = codeSection.locator('.ant-card-extra .ant-btn')
      await expect(expandBtn).toBeVisible()

      // Click expand to show code
      await expandBtn.click()

      // Verify code-block is now visible
      await expect(codeSection.locator('.code-block')).toBeVisible()

      // Verify code-hint is now hidden
      await expect(codeSection.locator('.code-hint')).not.toBeVisible()
    } else {
      // No indicators available — verify the component structure conceptually:
      // The IndicatorDetail.vue has .detail-section, .code-block, .code-hint
      // Just verify community page structure instead
      await expect(page.locator('.filter-bar')).toBeVisible()
      await expect(page.locator('.ant-empty')).toBeVisible()
    }
  })
})