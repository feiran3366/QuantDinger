// spec: tests/e2e/test-plan-axiquant.md
// seed: tests/e2e/seed.spec.ts

import { test, expect } from '../helpers'

test.describe('Authentication', () => {
  test('Authenticated user redirected from login', async ({ page }) => {
    // 1. Set valid token in localStorage using setAuth helper
    await page.goto('http://localhost:8889/#/user/login')
    await page.evaluate(() => localStorage.setItem('token', 'test-auth-token-value'))
    const token = await page.evaluate(() => localStorage.getItem('token'))
    expect(token).toBe('test-auth-token-value')

    // 2. Navigate to /#/user/login
    await page.goto('http://localhost:8889/#/user/login')

    // 3. Expect redirect to /agent
    await expect(page).toHaveURL(/.*agent/, { timeout: 10000 })
  })
})
