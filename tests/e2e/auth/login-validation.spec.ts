// spec: tests/e2e/test-plan-axiquant.md
// seed: tests/e2e/seed.spec.ts

import { test, expect } from '../helpers'

test.describe('Authentication', () => {
  test('Login form validation', async ({ page }) => {
    // 1. Navigate to login page
    await page.goto('http://localhost:8889/#/user/login')
    await expect(page.locator('.login-card')).toBeVisible()

    // 2. Click login without filling fields
    await page.locator('.login-card .ant-btn-primary').click()

    // 3. Expect validation errors appear
    await expect(page.locator('.login-card .ant-form-item-explain-error')).toHaveCount(2)

    // 4. Enter username only, click login
    await page.getByRole('textbox', { name: '用户名' }).click()
    await page.getByRole('textbox', { name: '用户名' }).type('admin')
    await page.locator('.login-card .ant-btn-primary').click()

    // 5. Expect validation error on password field only
    const passwordErrors = page.locator(
      '.login-card .ant-form-item-with-help .ant-form-item-explain-error'
    )
    await expect(passwordErrors).toBeVisible()
  })
})
