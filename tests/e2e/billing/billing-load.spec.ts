// spec: tests/e2e/billing/billing-load.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden, ensureAuthenticated } from '../helpers'

test.describe('Billing - Page Load', () => {
  test('Billing page loads with status card and statistics', async ({ page, loggedInPage }) => {
    // 1. Navigate to billing page
    await page.goto(appUrl('/billing'))

    // 2. Check auth — may be redirected to login during batch runs
    await ensureAuthenticated(page)
    // After ensureAuthenticated we may be on agent page; navigate to billing
    if (!page.url().includes('/billing')) {
      await page.goto(appUrl('/billing'))
    }

    // 3. Wait for billing page container
    const billingPage = page.locator('.billing-page')
    await expect(billingPage).toBeVisible({ timeout: 15000 })

    // 4. Wait for loading spinners to disappear
    await waitForSpinHidden(page)

    // 5. Re-check auth before detailed assertions — API calls may trigger 401
    //    causing the interceptor to clear token and redirect to login
    await ensureAuthenticated(page)
    if (!page.url().includes('/billing')) {
      await page.goto(appUrl('/billing'))
      await waitForSpinHidden(page)
    }

    // 6. Verify status card is visible (title: "当前状态")
    const statusCard = page.locator('.ant-card').filter({ hasText: '当前状态' })
    await expect(statusCard).toBeVisible({ timeout: 10000 })

    // 7. Verify the billing page contains Ant Design statistics
    const statistics = page.locator('.billing-page .ant-statistic')
    const statCount = await statistics.count()
    // At least the credits balance statistic should exist
    expect(statCount).toBeGreaterThanOrEqual(1)
  })
})