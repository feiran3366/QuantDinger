// spec: tests/e2e/settings/notification-config.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Settings - Notification Config', () => {
  test('Notification Config tab displays webhook form fields', async ({ page, loggedInPage }) => {
    // 1. Navigate to settings page
    await page.goto(appUrl('/settings'))

    // 2. Wait for settings page container
    await page.waitForSelector('.settings-page', { state: 'visible', timeout: 10000 })

    // 3. Wait for loading spinners to disappear
    await waitForSpinHidden(page)

    // 4. Click the Notification tab (Chinese: "推送通知配置")
    const notificationTab = page.locator('.ant-tabs-tab').filter({ hasText: '通知' })
    await notificationTab.click()

    // 5. Verify notification tab becomes active
    await expect(page.locator('.ant-tabs-tab-active')).toContainText('通知')

    // 6. Wait for notification tab content to load
    await waitForSpinHidden(page)

    // 7. Verify WeChat webhook field (label: "企业微信 Webhook")
    const wechatLabel = page.locator('.ant-form-item-label').filter({ hasText: '企业微信' })
    await expect(wechatLabel).toBeVisible({ timeout: 5000 })
    const wechatInput = page.locator('.ant-form-item').filter({ has: wechatLabel }).locator('input')
    await expect(wechatInput).toBeVisible()

    // 8. Verify Feishu webhook field (label: "飞书 Webhook")
    const feishuLabel = page.locator('.ant-form-item-label').filter({ hasText: '飞书' })
    await expect(feishuLabel).toBeVisible()
    const feishuInput = page.locator('.ant-form-item').filter({ has: feishuLabel }).locator('input')
    await expect(feishuInput).toBeVisible()

    // 9. Verify DingTalk webhook field (label: "钉钉 Webhook")
    const dingdingLabel = page.locator('.ant-form-item-label').filter({ hasText: '钉钉' })
    await expect(dingdingLabel).toBeVisible()
    const dingdingInput = page.locator('.ant-form-item').filter({ has: dingdingLabel }).locator('input')
    await expect(dingdingInput).toBeVisible()

    // 10. Verify Save button is visible (Chinese: "保存配置")
    const saveBtn = page.getByRole('button', { name: '保存配置' })
    await expect(saveBtn).toBeVisible()
  })
})