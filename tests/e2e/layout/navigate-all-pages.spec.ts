// spec: tests/e2e/layout/navigate-all-pages.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Layout', () => {
  test('Navigate to main pages via sidebar menu items', async ({ loggedInPage, page }) => {
    // loggedInPage already navigated to agent — verify layout
    await waitForSpinHidden(page)

    // Helper: safely navigate and verify, handling potential auth timeouts
    const navigateAndVerify = async (menuPattern: RegExp, urlPattern: RegExp) => {
      // Check if we're still authenticated (not redirected to login)
      const currentUrl = page.url()
      if (currentUrl.includes('/user/login')) {
        // Re-authenticate if session expired
        const response = await page.request.post('http://localhost:5888/api/auth/login', {
          data: { username: 'admin', password: '123456' },
        })
        const body = await response.json()
        const token = body.data.token
        await page.evaluate((t) => localStorage.setItem('token', t), token)
        await page.goto(appUrl('/agent'))
        await page.waitForSelector('.agent-chat-page', { timeout: 15000 })
      }

      await page.getByRole('menuitem', { name: menuPattern }).click()
      await expect(page).toHaveURL(urlPattern, { timeout: 10000 })
      // Use safe spin wait that doesn't block on persistent spinners
      const spin = page.locator('.ant-spin-spinning')
      try {
        if (await spin.isVisible({ timeout: 3000 }).catch(() => false)) {
          await spin.waitFor({ state: 'hidden', timeout: 30000 })
        }
      } catch {
        // Continue anyway
      }
    }

    // Navigate to each page
    await navigateAndVerify(/AI 助手/, /#\/agent/)
    await navigateAndVerify(/模拟策略/, /#\/sim-strategy/)
    await navigateAndVerify(/指标市场/, /#\/indicator-community/)
    await navigateAndVerify(/系统设置/, /#\/settings/)
    await navigateAndVerify(/个人中心/, /#\/profile/)
  })
})