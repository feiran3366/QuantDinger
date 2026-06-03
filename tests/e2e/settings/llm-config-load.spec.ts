// spec: tests/e2e/settings/llm-config-load.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Settings - LLM Config Load', () => {
  test('LLM Config tab loads and displays form fields', async ({ page, loggedInPage }) => {
    // 1. Navigate to settings page
    await page.goto(appUrl('/settings'))

    // 2. Wait for settings page container
    await page.waitForSelector('.settings-page', { state: 'visible', timeout: 10000 })

    // 3. Wait for loading spinners to disappear
    await waitForSpinHidden(page)

    // 4. Verify LLM Config tab is active by default (Chinese label: "LLM 配置")
    const activeTab = page.locator('.ant-tabs-tab-active')
    await expect(activeTab).toBeVisible()
    await expect(activeTab).toContainText('LLM')

    // 5. Verify provider select is visible (label: "提供商")
    const providerLabel = page.locator('.ant-form-item-label').filter({ hasText: '提供商' })
    await expect(providerLabel).toBeVisible()
    const providerSelect = page.locator('.ant-select').first()
    await expect(providerSelect).toBeVisible()

    // 6. Verify API key field is visible (label: "API Key")
    // Use the actual input inside a-input-password, not the affix-wrapper which causes strict mode violation
    const apiKeyLabel = page.locator('.ant-form-item-label').filter({ hasText: 'API Key' })
    await expect(apiKeyLabel).toBeVisible()
    const apiKeyInput = page.locator('.ant-form-item').filter({ has: apiKeyLabel }).locator('input')
    await expect(apiKeyInput).toBeVisible()

    // 7. Verify base URL field is visible (label: "Base URL")
    const baseUrlLabel = page.locator('.ant-form-item-label').filter({ hasText: 'Base URL' })
    await expect(baseUrlLabel).toBeVisible()
    const baseUrlInput = page.locator('.ant-form-item').filter({ has: baseUrlLabel }).locator('input')
    await expect(baseUrlInput).toBeVisible()

    // 8. Verify model select is visible (label: "模型")
    const modelLabel = page.locator('.ant-form-item-label').filter({ hasText: '模型' })
    await expect(modelLabel).toBeVisible()
    const modelSelect = page.locator('.ant-form-item').filter({ has: modelLabel }).locator('.ant-select')
    await expect(modelSelect).toBeVisible()

    // 9. Verify Save button is visible (Chinese: "保存配置")
    const saveBtn = page.getByRole('button', { name: '保存配置' })
    await expect(saveBtn).toBeVisible()

    // 10. Verify Test Connection button is visible (Chinese: "测试连接")
    const testBtn = page.getByRole('button', { name: '测试连接' })
    await expect(testBtn).toBeVisible()
  })
})