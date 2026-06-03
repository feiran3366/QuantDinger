// spec: tests/e2e/test-plan-axiquant.md
// seed: tests/e2e/seed.spec.ts

import { test, expect } from '../helpers'

test.describe('Authentication', () => {
  test('Auth guard redirects', async ({ page }) => {
    // 1. Clear localStorage token
    await page.goto('http://localhost:8889/#/user/login')
    await page.evaluate(() => localStorage.removeItem('token'))

    // 2. Navigate to /#/agent
    await page.goto('http://localhost:8889/#/agent')

    // 3. Expect redirect to /user/login
    await expect(page).toHaveURL(/.*user\/login/, { timeout: 10000 })

    // 4. Navigate to /#/sim-strategy
    await page.goto('http://localhost:8889/#/sim-strategy')

    // 5. Expect redirect to /user/login
    await expect(page).toHaveURL(/.*user\/login/, { timeout: 10000 })
  })
})
