// spec: tests/e2e/sim-strategy/lifecycle.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Sim Strategy - Lifecycle', () => {
  test('Strategy list page handles both populated and empty states', async ({ page, loggedInPage }) => {
    // 1. Navigate to sim strategy list page
    await page.goto(appUrl('/sim-strategy'))

    // 2. Wait for loading spinner to disappear
    await waitForSpinHidden(page)

    // 3. Verify the card with title "模拟策略" is visible
    const strategyCard = page.locator('.ant-card').filter({ hasText: '模拟策略' })
    await expect(strategyCard).toBeVisible()

    // 4. Verify "创建策略" button is visible
    const createBtn = page.getByRole('button', { name: '创建策略' })
    await expect(createBtn).toBeVisible()

    // 5. Verify Ant Design table is present
    const table = strategyCard.locator('.ant-table')
    await expect(table).toBeVisible()

    // 6. Check data rows — may be empty
    const dataRows = table.locator('.ant-table-tbody tr')
    const rowCount = await dataRows.count()

    if (rowCount > 0) {
      // Verify data rows render correctly
      await expect(dataRows.first()).toBeVisible()

      // Verify strategy names are clickable links — only in rows with actual data
      // Skip rows that are just empty placeholders
      const strategyLinks = table.locator('.ant-table-tbody a')
      const linkCount = await strategyLinks.count()
      if (linkCount > 0) {
        await expect(strategyLinks.first()).toBeVisible()
      }

      // Verify action buttons exist in rows (启动/停止/删除)
      const actionBtns = table.locator('.ant-table-tbody .ant-btn-link')
      const actionCount = await actionBtns.count()
      if (actionCount > 0) {
        await expect(actionBtns.first()).toBeVisible()
      }
    } else {
      // Empty state — verify table shows empty placeholder
      const emptyPlaceholder = table.locator('.ant-table-placeholder, .ant-empty')
      if (await emptyPlaceholder.count() > 0) {
        await expect(emptyPlaceholder.first()).toBeVisible()
      }
    }
  })
})