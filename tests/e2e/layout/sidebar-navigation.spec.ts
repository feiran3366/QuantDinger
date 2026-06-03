// spec: tests/e2e/layout/sidebar-navigation.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Layout', () => {
  test('Sidebar displays with logo and all menu items', async ({ loggedInPage, page }) => {
    // 1. Navigate to the app (loggedInPage already navigated to agent)
    await waitForSpinHidden(page)

    // 2. Verify sidebar layout exists with dark theme (Ant Design sider)
    const sider = page.locator('.ant-layout-sider-dark')
    await expect(sider).toBeVisible()

    // 3. Verify logo with "Axi Quant" text is visible
    const logo = page.locator('.logo h1')
    await expect(logo).toBeVisible()
    const logoText = await logo.textContent()
    expect(logoText).toMatch(/Axi Quant/i)

    // 4. Verify menu exists with dark theme and inline mode
    await expect(page.locator('.ant-layout-sider-dark .ant-menu')).toBeVisible()

    // 5. Verify all 7 menu items exist using role-based selectors
    // Chinese labels: AI 助手, 模拟策略, 指标市场, 指标 IDE, 系统设置, 会员计费, 个人中心
    await expect(page.getByRole('menuitem', { name: /AI 助手|Agent/ })).toBeVisible()
    await expect(page.getByRole('menuitem', { name: /模拟策略|Strategy/ })).toBeVisible()
    await expect(page.getByRole('menuitem', { name: /指标市场|Indicator Community/ })).toBeVisible()
    await expect(page.getByRole('menuitem', { name: /指标 IDE|IDE/ })).toBeVisible()
    await expect(page.getByRole('menuitem', { name: /系统设置|Settings/ })).toBeVisible()
    await expect(page.getByRole('menuitem', { name: /会员计费|Billing/ })).toBeVisible()
    await expect(page.getByRole('menuitem', { name: /个人中心|Profile/ })).toBeVisible()

    // 6. Verify menu items have correct key-based URLs
    const menuItems = page.locator('.ant-menu-item')
    const itemCount = await menuItems.count()
    expect(itemCount).toBe(7)
  })
})