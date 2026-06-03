// spec: tests/e2e/indicator/search.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden, ensureAuthenticated } from '../helpers'

test.describe('Indicator Community Search', () => {
  test('Search input exists in filter bar and accepts text', async ({ loggedInPage, page }) => {
    // 1. Navigate to indicator community page
    await page.goto(appUrl('/indicator-community'))

    // 2. Check auth — may be redirected to login during batch runs
    //    ensureAuthenticated re-auths and navigates to agent, then we re-navigate
    await ensureAuthenticated(page)
    // After ensureAuthenticated we may be on agent page; navigate to target
    await page.goto(appUrl('/indicator-community'))
    await waitForSpinHidden(page)

    // 3. Verify filter bar is visible
    await expect(page.locator('.filter-bar')).toBeVisible({ timeout: 10000 })

    // 4. Verify search input exists — use getByPlaceholder for stability
    const searchInput = page.getByPlaceholder('搜索指标...')
    await expect(searchInput).toBeVisible()

    // 5. Fill the search input
    await searchInput.fill('MACD')

    // 6. Verify the value was set
    await expect(searchInput).toHaveValue('MACD')

    // 7. Press Enter to trigger search
    await searchInput.press('Enter')
    await waitForSpinHidden(page)

    // 8. Verify either results or empty state exists
    const hasResults = await page.locator('.indicator-card').first().isVisible({ timeout: 5000 }).catch(() => false)
    const hasEmpty = await page.locator('.ant-empty').isVisible().catch(() => false)
    expect(hasResults || hasEmpty).toBe(true)

    // 9. Clear the search input
    await searchInput.clear()
    await searchInput.press('Enter')
    await waitForSpinHidden(page)
  })
})