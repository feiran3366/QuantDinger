// spec: tests/e2e/settings/llm-config-save.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden, ensureAuthenticated } from '../helpers'

test.describe('Settings - LLM Config Save', () => {
  test('Save button exists and form can be interacted with', async ({ page, loggedInPage }) => {
    // 1. Navigate to settings page
    await page.goto(appUrl('/settings'))

    // 2. Check auth — may be redirected to login during batch runs
    await ensureAuthenticated(page)
    if (!page.url().includes('/settings')) {
      await page.goto(appUrl('/settings'))
    }

    // 3. Wait for settings page container
    await expect(page.locator('.settings-page')).toBeVisible({ timeout: 15000 })

    // 4. Wait for loading spinners to disappear
    await waitForSpinHidden(page)

    // 5. Verify LLM Config tab is active
    const activeTab = page.locator('.ant-tabs-tab-active')
    await expect(activeTab).toContainText('LLM')

    // 6. Verify provider dropdown can be clicked
    const providerSelect = page.locator('.ant-select').first()
    await expect(providerSelect).toBeVisible()

    // 7. Verify API key input can receive text
    const apiKeyFormItem = page.locator('.ant-form-item').filter({ hasText: 'API Key' })
    const apiKeyInput = apiKeyFormItem.locator('input')
    await expect(apiKeyInput).toBeVisible()
    await apiKeyInput.fill('sk-test-key-12345')

    // 8. Verify base URL input can receive text
    const baseUrlFormItem = page.locator('.ant-form-item').filter({ hasText: 'Base URL' })
    const baseUrlInput = baseUrlFormItem.locator('input')
    await expect(baseUrlInput).toBeVisible()
    await baseUrlInput.fill('https://api.openai.com/v1')

    // 9. Verify Save button exists and is clickable (verify UI structure only)
    //    Ant Design renders "保 存 配 置" with spaces — use regex
    const saveBtn = page.getByRole('button', { name: /保\s*存\s*配\s*置/ })
    await expect(saveBtn).toBeVisible()
    await expect(saveBtn).toBeEnabled()
  })
})