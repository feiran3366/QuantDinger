// spec: tests/e2e/indicator/sort.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Indicator Community Sort', () => {
  test('Sort dropdown exists with score, newest, hot, price options', async ({ loggedInPage, page }) => {
    // 1. Navigate to indicator community page
    await page.goto(appUrl('/indicator-community'))
    await waitForSpinHidden(page)

    // 2. Verify filter bar is visible
    await expect(page.locator('.filter-bar')).toBeVisible()

    // 3. Verify sort dropdown exists — the second select in the filter bar
    const selectsInFilterBar = page.locator('.filter-bar .ant-select')
    const selectCount = await selectsInFilterBar.count()
    expect(selectCount).toBeGreaterThanOrEqual(2)

    // The sort dropdown is the second select — use a fresh locator each time
    // to avoid stale reference issues with Ant Design Vue portals
    const sortSelectSelector = page.locator('.filter-bar .ant-select').nth(1)

    // 4. Open sort dropdown by clicking the selector — use force to avoid detachment issues
    await sortSelectSelector.click({ force: true })

    // 5. Wait for dropdown options to appear in the portal
    // Ant Design Vue renders dropdown options in a separate DOM node (portal)
    const dropdownOptions = page.locator('.ant-select-dropdown .ant-select-item-option')
    await expect(dropdownOptions.first()).toBeVisible({ timeout: 10000 })

    // 6. Verify sort options include expected choices
    const optionTexts = await dropdownOptions.allTextContents()
    const hasScore = optionTexts.some((t) => t.includes('评分') || t.includes('Score'))
    const hasNewest = optionTexts.some((t) => t.includes('最新') || t.includes('Newest'))
    const hasHot = optionTexts.some((t) => t.includes('热') || t.includes('Hot'))
    const hasPrice = optionTexts.some((t) => t.includes('价格') || t.includes('Price'))
    expect(hasScore).toBe(true)
    expect(hasNewest).toBe(true)
    expect(hasHot).toBe(true)
    expect(hasPrice).toBe(true)

    // 7. Select the first option to close dropdown cleanly
    await dropdownOptions.first().click()
    await waitForSpinHidden(page)
  })
})