import { test } from '@playwright/test'

test('seed', async ({ page }) => {
  await page.goto('http://localhost:8889/agent')

  // Check if we are on login page and login if needed
  const loginButton = page.getByRole('button', { name: '登 录' })
  if (await loginButton.isVisible({ timeout: 5000 }).catch(() => false)) {
    await page.getByRole('textbox', { name: '用户名' }).fill('quantdinger')
    await page.getByRole('textbox', { name: '密码' }).fill('123456')
    await loginButton.click()
    await page.waitForURL('**/agent**', { timeout: 10000 })
  }
})
