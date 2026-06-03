// spec: tests/e2e/test-plan-axiquant.md
// seed: tests/e2e/seed.spec.ts

import { test, expect } from '../helpers'

test.describe('Authentication', () => {
  test('Logout', async ({ page, loggedInPage }) => {
    // 1. Login with valid credentials (loggedInPage fixture handles login)
    // Page is already on /agent after loggedInPage fixture runs

    // 2. Click logout button in header (.app-header .ant-btn-text)
    await page.locator('.app-header .ant-btn-text').click()

    // 3. Expect token removed from localStorage
    const token = await page.evaluate(() => localStorage.getItem('token'))
    expect(token).toBeNull()

    // 4. Expect redirect to login page
    await expect(page).toHaveURL(/.*user\/login/, { timeout: 10000 })
  })
})
