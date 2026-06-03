// spec: tests/e2e/sim-strategy/list-load.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Sim Strategy - List Load', () => {
  test('List page loads with card title and create button', async ({ page, loggedInPage }) => {
    // 1. Navigate to sim strategy list page
    await page.goto(appUrl('/sim-strategy'))

    // 2. Wait for loading spinner to disappear
    await waitForSpinHidden(page)

    // 3. Verify the card with title "模拟策略" is visible (Ant Design a-card)
    const strategyCard = page.locator('.ant-card').filter({ hasText: '模拟策略' })
    await expect(strategyCard).toBeVisible({ timeout: 10000 })

    // 4. Verify "创建策略" button is visible (Ant Design a-button in card extra)
    const createBtn = page.getByRole('button', { name: '创建策略' })
    await expect(createBtn).toBeVisible()

    // 5. Verify table structure exists (Ant Design a-table)
    const table = page.locator('.ant-card .ant-table')
    await expect(table).toBeVisible()

    // 6. Verify table headers are visible (Chinese: 策略名称, 状态, 操作)
    const tableHeaders = table.locator('.ant-table-thead th')
    await expect(tableHeaders.first()).toBeVisible()

    // 7. Handle both populated and empty states gracefully
    const dataRows = table.locator('.ant-table-tbody tr')
    const rowCount = await dataRows.count()
    if (rowCount > 0) {
      await expect(dataRows.first()).toBeVisible()
    } else {
      // Empty state — verify Ant Design empty placeholder
      const emptyPlaceholder = table.locator('.ant-table-placeholder, .ant-empty')
      if (await emptyPlaceholder.count() > 0) {
        await expect(emptyPlaceholder.first()).toBeVisible()
      }
    }
  })
})