import { test, expect } from '../helpers'

test.describe('Authentication', () => {
  test('Login with valid credentials', async ({ page }) => {
    await page.goto('http://localhost:8889')

    await expect(page).toHaveURL(/.*user\/login/)
    await expect(page.locator('.login-card')).toBeVisible()

    // Use type() instead of fill() to trigger Vue's v-model reactivity
    const usernameInput = page.getByRole('textbox', { name: '用户名' })
    const passwordInput = page.getByRole('textbox', { name: '密码' })

    await usernameInput.click()
    await usernameInput.type('admin')

    await passwordInput.click()
    await passwordInput.type('123456')

    // Click submit and wait for navigation
    await page.locator('.login-card .ant-btn-primary').click()
    await expect(page).toHaveURL(/.*agent/, { timeout: 15000 })

    const token = await page.evaluate(() => localStorage.getItem('token'))
    expect(token).toBeTruthy()
  })
})