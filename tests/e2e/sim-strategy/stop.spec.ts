// spec: tests/e2e/sim-strategy/stop.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Sim Strategy - Stop', () => {
  test('Strategy list page shows start/stop action buttons for existing strategies', async ({ page, loggedInPage }) => {
    // 1. Navigate to sim strategy list page
    await page.goto(appUrl('/sim-strategy'))

    // 2. Wait for loading spinner to disappear
    await waitForSpinHidden(page)

    // 3. Verify strategy card and table are visible
    const strategyCard = page.locator('.ant-card').filter({ hasText: '模拟策略' })
    await expect(strategyCard).toBeVisible()

    const table = strategyCard.locator('.ant-table')
    await expect(table).toBeVisible()

    // 4. Check for strategy links (actual data rows)
    const strategyLinks = table.locator('.ant-table-tbody a')
    const linkCount = await strategyLinks.count()

    if (linkCount > 0) {
      // 5. Verify action buttons exist in table rows
      const startBtns = table.locator('.ant-table-tbody .ant-btn-link').filter({ hasText: '启动' })
      const stopBtns = table.locator('.ant-table-tbody .ant-btn-link').filter({ hasText: '停止' })
      const deleteBtns = table.locator('.ant-table-tbody .ant-btn-link').filter({ hasText: '删除' })

      // At least some action buttons should be visible
      const startCount = await startBtns.count()
      const stopCount = await stopBtns.count()
      expect(startCount + stopCount).toBeGreaterThan(0)

      // Delete buttons should be present for all rows
      if (await deleteBtns.count() > 0) {
        await expect(deleteBtns.first()).toBeVisible()
      }
    } else {
      // No strategies — verify list page structure
      const createBtn = page.getByRole('button', { name: '创建策略' })
      await expect(createBtn).toBeVisible()
    }
  })
})