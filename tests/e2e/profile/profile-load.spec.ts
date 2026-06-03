// spec: tests/e2e/profile/profile-load.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Profile - Page Load', () => {
  test('Profile page loads with info, password, and credits tabs', async ({ page, loggedInPage }) => {
    // 1. Navigate to profile page
    await page.goto(appUrl('/profile'))

    // 2. Wait for profile page container
    await page.waitForSelector('.profile-page', { state: 'visible', timeout: 10000 })

    // 3. Wait for loading spinners to disappear
    await waitForSpinHidden(page)

    // 4. Verify tabs container is visible
    const tabsContainer = page.locator('.profile-page .ant-tabs')
    await expect(tabsContainer).toBeVisible()

    // 5. Verify Info tab exists with Chinese label (Chinese: "个人信息")
    const infoTab = page.locator('.ant-tabs-tab').filter({ hasText: '个人信息' })
    await expect(infoTab).toBeVisible()

    // 6. Verify Info tab is active by default
    const activeTab = page.locator('.ant-tabs-tab-active')
    await expect(activeTab).toContainText('个人信息')

    // 7. Verify Password tab exists (Chinese: "修改密码")
    const passwordTab = page.locator('.ant-tabs-tab').filter({ hasText: '修改密码' })
    await expect(passwordTab).toBeVisible()

    // 8. Verify Credits tab exists (Chinese: "积分记录")
    const creditsTab = page.locator('.ant-tabs-tab').filter({ hasText: '积分记录' })
    await expect(creditsTab).toBeVisible()

    // 9. Click Password tab and verify it becomes active
    await passwordTab.click()
    await expect(page.locator('.ant-tabs-tab-active')).toContainText('修改密码')

    // 10. Click Credits tab and verify it becomes active
    await creditsTab.click()
    await expect(page.locator('.ant-tabs-tab-active')).toContainText('积分记录')

    // 11. Click back to Info tab
    await infoTab.click()
    await expect(page.locator('.ant-tabs-tab-active')).toContainText('个人信息')
  })
})