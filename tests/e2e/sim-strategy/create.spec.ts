// spec: tests/e2e/sim-strategy/create.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Sim Strategy - Create', () => {
  test('Create button navigates to create page with form', async ({ page, loggedInPage }) => {
    // 1. Navigate to sim strategy list page
    await page.goto(appUrl('/sim-strategy'))

    // 2. Wait for loading spinner to disappear
    await waitForSpinHidden(page)

    // 3. Verify create button is visible and click it
    //    Ant Design Vue renders accessible name as "创 建 策 略" with spaces
    const createBtn = page.getByRole('button', { name: /创\s*建\s*策\s*略/ })
    await expect(createBtn).toBeVisible()
    await createBtn.click()

    // 4. Verify navigation to create page
    await page.waitForURL('**/sim-strategy/create')

    // 5. Wait for form to be visible
    await waitForSpinHidden(page)

    // 6. Verify the card with title is visible
    const createCard = page.locator('.ant-card').filter({ hasText: '创建策略' })
    await expect(createCard).toBeVisible({ timeout: 10000 })

    // 7. Verify Ant Design form is visible
    const form = page.locator('.ant-form')
    await expect(form).toBeVisible()

    // 8. Verify strategy name field (label: "策略名称")
    const nameFormItem = page.locator('.ant-form-item').filter({ hasText: '策略名称' })
    await expect(nameFormItem).toBeVisible()
    const nameInput = nameFormItem.locator('input')
    await expect(nameInput).toBeVisible()

    // 9. Verify strategy code textarea (label: "策略代码")
    const codeFormItem = page.locator('.ant-form-item').filter({ hasText: '策略代码' })
    await expect(codeFormItem).toBeVisible()
    const codeTextarea = codeFormItem.locator('textarea')
    await expect(codeTextarea).toBeVisible()

    // Ant Design Vue renders "创 建" (space between chars) as accessible name
    //    Use regex to match either "创建" or "创 建"
    const submitBtn = page.getByRole('button', { name: /创\s*建/ })
    await expect(submitBtn).toBeVisible()

    // 11. Verify cancel button
    const cancelBtn = page.getByRole('button', { name: /取\s*消/ })
    await expect(cancelBtn).toBeVisible()
  })
})