// spec: tests/e2e/test-plan-axiquant.md
// seed: tests/e2e/seed.spec.ts

import { test, expect } from '../helpers'

test.describe('Authentication', () => {
  test('Login with invalid credentials', async ({ page }) => {
    // 1. Navigate to login page
    await page.goto('http://localhost:8889/#/user/login')
    await expect(page.locator('.login-card')).toBeVisible()

    // 2. Enter invalid username
    await page.getByRole('textbox', { name: '用户名' }).click()
    await page.getByRole('textbox', { name: '用户名' }).type('invalid_user')

    // 3. Enter invalid password
    await page.getByRole('textbox', { name: '密码' }).click()
    await page.getByRole('textbox', { name: '密码' }).type('invalid_pass')

    // 4. Click login submit button
    await page.locator('.login-card .ant-btn-primary').click()

    // 5. Expect error message toast is displayed
    await expect(page.locator('.ant-message')).toBeVisible({ timeout: 10000 })

    // 6. Expect user remains on login page
    await expect(page).toHaveURL(/.*user\/login/)

    // 7. Expect no token in localStorage
    const token = await page.evaluate(() => localStorage.getItem('token'))
    expect(token).toBeNull()
  })
})
