// spec: tests/e2e/indicator/filter-pricing.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden, ensureAuthenticated } from '../helpers'

test.describe('Indicator Community Pricing Filter', () => {
  test('Pricing filter dropdown exists with pricing type options', async ({ loggedInPage, page }) => {
    // 1. Navigate to indicator community page
    await page.goto(appUrl('/indicator-community'))

    // 2. Check auth — may be redirected to login during batch runs
    await ensureAuthenticated(page)
    if (!page.url().includes('/indicator-community')) {
      await page.goto(appUrl('/indicator-community'))
    }

    await waitForSpinHidden(page)

    // 3. Verify filter bar is visible
    await expect(page.locator('.filter-bar')).toBeVisible({ timeout: 10000 })

    // 4. Verify pricing filter dropdown exists (first select in filter bar)
    const pricingDropdown = page.locator('.filter-bar .ant-select').first()
    await expect(pricingDropdown).toBeVisible()

    // 5. Open pricing filter dropdown — force click to handle Ant Design re-render
    await pricingDropdown.click({ force: true })

    // 6. Verify dropdown options appear (All, Free, Paid)
    // Chinese labels: 全部, 免费, 付费
    const dropdownOptions = page.locator('.ant-select-dropdown .ant-select-item-option')
    await expect(dropdownOptions.first()).toBeVisible({ timeout: 10000 })

    // 7. Verify at least 3 options exist (All, Free, Paid)
    const optionCount = await dropdownOptions.count()
    expect(optionCount).toBeGreaterThanOrEqual(3)

    // 8. Verify specific option texts appear
    const optionTexts = await dropdownOptions.allTextContents()
    const hasAll = optionTexts.some((t) => t.includes('全部') || t.includes('All'))
    const hasFree = optionTexts.some((t) => t.includes('免费') || t.includes('Free'))
    const hasPaid = optionTexts.some((t) => t.includes('付费') || t.includes('Paid'))
    expect(hasAll).toBe(true)
    expect(hasFree).toBe(true)
    expect(hasPaid).toBe(true)

    // 9. Close dropdown by selecting the default "All" option
    await dropdownOptions.first().click()
    await waitForSpinHidden(page)
  })
})