// spec: tests/e2e/sim-strategy/position-chart.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Sim Strategy - Position Chart', () => {
  test('Strategy detail page structure is valid when data exists', async ({ page, loggedInPage }) => {
    // 1. Navigate to sim strategy list page
    await page.goto(appUrl('/sim-strategy'))

    // 2. Wait for loading spinner to disappear
    await waitForSpinHidden(page)

    // 3. Check if strategies exist in the table
    const strategyCard = page.locator('.ant-card').filter({ hasText: '模拟策略' })
    await expect(strategyCard).toBeVisible()

    const table = strategyCard.locator('.ant-table')
    await expect(table).toBeVisible()

    // Check for actual strategy links (not just empty placeholder rows)
    const strategyLinks = table.locator('.ant-table-tbody a')
    const linkCount = await strategyLinks.count()

    if (linkCount > 0) {
      // 4. Click first strategy link to navigate to detail page
      await strategyLinks.first().click()
      await page.waitForURL('**/sim-strategy/**')

      // 5. Wait for detail page content to load
      await waitForSpinHidden(page)

      // 6. Verify strategy detail page structure
      //    The detail page has descriptions and statistics
      await expect(page.locator('.ant-descriptions')).toBeVisible({ timeout: 10000 })
      await expect(page.locator('.ant-statistic').first()).toBeVisible()

      // 7. Check for equity curve card if present
      const equityCard = page.locator('.ant-card').filter({ hasText: '净值曲线' })
      if (await equityCard.isVisible().catch(() => false)) {
        // Verify chart container is present
        const chartContainer = equityCard.locator('.ant-card-body')
        await expect(chartContainer).toBeVisible()
      }
    } else {
      // No strategies — verify list page loads correctly
      await expect(strategyCard).toBeVisible()
      const createBtn = page.getByRole('button', { name: '创建策略' })
      await expect(createBtn).toBeVisible()
    }
  })
})