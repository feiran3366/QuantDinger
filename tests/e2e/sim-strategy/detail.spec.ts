// spec: tests/e2e/sim-strategy/detail.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Sim Strategy - Detail', () => {
  test('Detail view structure when strategies exist or empty state', async ({ page, loggedInPage }) => {
    // 1. Navigate to sim strategy list page
    await page.goto(appUrl('/sim-strategy'))

    // 2. Wait for loading spinner to disappear
    await waitForSpinHidden(page)

    // 3. Check if actual strategy data rows exist (not the "No data" placeholder)
    //    Ant Design shows "No data" as a row in .ant-table-tbody tr, but
    //    actual data rows have the class .ant-table-row
    const dataRows = page.locator('.ant-table-tbody tr.ant-table-row')
    const rowCount = await dataRows.count()

    if (rowCount > 0) {
      // 4. Click first strategy link to navigate to detail
      const firstStrategyLink = page.locator('.ant-table-tbody a').first()
      await firstStrategyLink.click()
      await page.waitForURL('**/sim-strategy/**')

      // 5. Wait for detail page content to load
      await waitForSpinHidden(page)

      // 6. Verify Ant Design descriptions component is visible
      await expect(page.locator('.ant-descriptions')).toBeVisible({ timeout: 10000 })
    } else {
      // No strategies exist — verify the list page shows correctly with empty state
      const strategyCard = page.locator('.ant-card').filter({ hasText: '模拟策略' })
      await expect(strategyCard).toBeVisible()
      // Ant Design renders "创 建 策 畗" with spaces — use regex
      const createBtn = page.getByRole('button', { name: /创\s*建\s*策\s*略/ })
      await expect(createBtn).toBeVisible()
    }
  })
})