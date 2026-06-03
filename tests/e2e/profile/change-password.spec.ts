// spec: tests/e2e/profile/change-password.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Profile - Change Password', () => {
  test('Change password form fields are visible and interactive', async ({ page, loggedInPage }) => {
    // 1. Navigate to profile page
    await page.goto(appUrl('/profile'))

    // 2. Wait for profile page container
    await page.waitForSelector('.profile-page', { state: 'visible', timeout: 10000 })

    // 3. Wait for loading spinners to disappear
    await waitForSpinHidden(page)

    // 4. Click Password tab (Chinese: "修改密码")
    const passwordTab = page.locator('.ant-tabs-tab').filter({ hasText: '修改密码' })
    await passwordTab.click()
    await expect(page.locator('.ant-tabs-tab-active')).toContainText('修改密码')

    // 5. Wait for password form content to load
    await waitForSpinHidden(page)

    // 6. Verify old password field (label: "旧密码")
    // a-input-password renders input type="password" — use placeholder or label-based locator
    const oldPasswordFormItem = page.locator('.ant-form-item').filter({ hasText: '旧密码' })
    await expect(oldPasswordFormItem).toBeVisible({ timeout: 5000 })
    const oldPasswordInput = oldPasswordFormItem.locator('input')
    await expect(oldPasswordInput).toBeVisible()

    // 7. Verify new password field (label: "新密码")
    const newPasswordFormItem = page.locator('.ant-form-item').filter({ hasText: '新密码' })
    await expect(newPasswordFormItem).toBeVisible()
    const newPasswordInput = newPasswordFormItem.locator('input')
    await expect(newPasswordInput).toBeVisible()

    // 8. Verify confirm password field (label: "确认密码")
    const confirmPasswordFormItem = page.locator('.ant-form-item').filter({ hasText: '确认密码' })
    await expect(confirmPasswordFormItem).toBeVisible()
    const confirmPasswordInput = confirmPasswordFormItem.locator('input')
    await expect(confirmPasswordInput).toBeVisible()

    // 9. Verify submit button (Chinese: "修改密码")
    const submitBtn = page.getByRole('button', { name: '修改密码' })
    await expect(submitBtn).toBeVisible()

    // 10. Fill in the form to verify fields accept input
    await oldPasswordInput.fill('123456')
    await newPasswordInput.fill('NewPass123!')
    await confirmPasswordInput.fill('NewPass123!')

    // 11. Verify passwords are masked (type="password")
    const inputType = await newPasswordInput.getAttribute('type')
    expect(inputType).toBe('password')

    // 12. Verify submit button is still enabled after filling
    await expect(submitBtn).toBeEnabled()
  })
})