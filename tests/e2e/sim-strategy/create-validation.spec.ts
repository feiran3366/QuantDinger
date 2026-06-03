// spec: tests/e2e/sim-strategy/create-validation.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Sim Strategy - Create Validation', () => {
  test('Create form has required fields with validation rules', async ({ page, loggedInPage }) => {
    // 1. Navigate to sim strategy list page
    await page.goto(appUrl('/sim-strategy'))

    // 2. Wait for loading spinner to disappear
    await waitForSpinHidden(page)

    // 3. Click Create Strategy button — Ant Design renders "创 建 策 略" with spaces
    const createBtn = page.getByRole('button', { name: /创\s*建\s*策\s*略/ })
    await createBtn.click()
    await page.waitForURL('**/sim-strategy/create')

    // 4. Wait for form to be visible
    await waitForSpinHidden(page)

    // 5. Verify the create form exists
    const form = page.locator('.ant-form')
    await expect(form).toBeVisible()

    // 6. Verify required field: strategy name (label: "策略名称")
    const nameFormItem = page.locator('.ant-form-item').filter({ hasText: '策略名称' })
    await expect(nameFormItem).toBeVisible()

    // 7. Verify required field: strategy code (label: "策略代码")
    const codeFormItem = page.locator('.ant-form-item').filter({ hasText: '策略代码' })
    await expect(codeFormItem).toBeVisible()

    // 8. Verify the form has a submit button — Ant Design renders "创 建" (space between chars)
    //    Use regex to match either "创建" or "创 建"
    const submitBtn = page.getByRole('button', { name: /创\s*建/ })
    await expect(submitBtn).toBeVisible()

    // 9. Submit form without filling required fields to trigger validation
    await submitBtn.click()

    // 10. Verify validation errors appear on required fields
    const validationErrors = page.locator('.ant-form-item-explain-error')
    await expect(validationErrors.first()).toBeVisible({ timeout: 5000 })

    // 11. Verify name field shows validation error
    const nameError = nameFormItem.locator('.ant-form-item-explain-error')
    await expect(nameError).toBeVisible()

    // 12. Verify code field shows validation error
    const codeError = codeFormItem.locator('.ant-form-item-explain-error')
    await expect(codeError).toBeVisible()

    // 13. Fill name field and verify its error disappears
    const nameInput = nameFormItem.locator('input')
    await nameInput.fill('Test Strategy')
    // Trigger validation re-check by clicking submit again
    await submitBtn.click()

    // 14. Name error should be gone; code error should remain
    await expect(nameError).not.toBeVisible()
    await expect(codeError).toBeVisible()
  })
})