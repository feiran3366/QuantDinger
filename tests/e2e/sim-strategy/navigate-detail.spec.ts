// spec: tests/e2e/sim-strategy/navigate-detail.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Sim Strategy - Navigate Detail', () => {
  test('Strategy name link navigates to detail page when strategies exist', async ({ page, loggedInPage }) => {
    // 1. Navigate to sim strategy list page
    await page.goto(appUrl('/sim-strategy'))

    // 2. Wait for loading spinner to disappear
    await waitForSpinHidden(page)

    // 3. Check if actual strategy data rows exist (not "No data" placeholder)
    const dataRows = page.locator('.ant-table-tbody tr.ant-table-row')
    const rowCount = await dataRows.count()

    if (rowCount > 0) {
      // 4. Get the first strategy name link
      const firstLink = page.locator('.ant-table-tbody a').first()
      await expect(firstLink).toBeVisible()
      const strategyName = await firstLink.textContent()
      expect(strategyName).toBeTruthy()

      // 5. Click the first strategy name link
      await firstLink.click()

      // 6. Verify navigation to detail page
      await page.waitForURL('**/sim-strategy/**')

      // 7. Wait for detail page content to load
      await waitForSpinHidden(page)

      // 8. Verify Ant Design descriptions component is visible
      await expect(page.locator('.ant-descriptions')).toBeVisible({ timeout: 10000 })
    } else {
      // No strategies — verify list page loads correctly with create button
      const strategyCard = page.locator('.ant-card').filter({ hasText: '模拟策略' })
      await expect(strategyCard).toBeVisible()
      const createBtn = page.getByRole('button', { name: /创\s*建\s*策\s*略/ })
      await expect(createBtn).toBeVisible()
    }
  })
})