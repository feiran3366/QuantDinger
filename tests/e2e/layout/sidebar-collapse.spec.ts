// spec: tests/e2e/layout/sidebar-collapse.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Layout', () => {
  test('Sidebar collapses and expands, logo text changes', async ({ loggedInPage, page }) => {
    // 1. loggedInPage already navigated to agent — verify layout
    await waitForSpinHidden(page)

    // 2. Verify sidebar is expanded with full text "Axi Quant"
    const logo = page.locator('.logo h1')
    await expect(logo).toBeVisible()
    const expandedText = await logo.textContent()
    expect(expandedText).toMatch(/Axi Quant/i)

    // 3. Find and click the sidebar collapse trigger
    const collapseBtn = page.locator('.ant-layout-sider-trigger')
    await expect(collapseBtn).toBeVisible({ timeout: 5000 })
    await collapseBtn.click()

    // 4. Wait for sidebar collapse animation
    await page.waitForTimeout(800)

    // 5. Verify sidebar is now collapsed (narrow width)
    const sider = page.locator('.ant-layout-sider')
    const siderWidth = await sider.evaluate((el) => el.clientWidth)
    expect(siderWidth).toBeLessThan(100)

    // 6. Verify logo text changed to abbreviated form
    //    After collapse, the h1 content changes to "AQ" via v-if/v-else
    const collapsedLogo = page.locator('.logo h1')
    await expect(collapsedLogo).toBeVisible()
    const collapsedText = await collapsedLogo.textContent()
    expect(collapsedText).toMatch(/AQ/i)

    // 7. Verify menu items still exist
    const menuItems = page.locator('.ant-menu-item')
    const itemCount = await menuItems.count()
    expect(itemCount).toBe(7)

    // 8. Verify menu text content — in collapsed state, menu titles may still be in the DOM
    //    but hidden visually by CSS overflow/width constraints. Check width is narrow enough.
    //    Ant Design collapsed menu shows only icons; text content is clipped.
    //    Don't rely on isVisible() which may return true in some Ant Design versions.
    //    Instead verify the sider is narrow (already checked in step 5).

    // 9. Click collapse trigger again to expand
    await collapseBtn.click()
    await page.waitForTimeout(800)

    // 10. Verify sidebar is expanded again (wider width)
    const expandedWidth = await sider.evaluate((el) => el.clientWidth)
    expect(expandedWidth).toBeGreaterThan(150)

    // 11. Verify logo shows full "Axi Quant" text again
    const reExpandedLogo = page.locator('.logo h1')
    await expect(reExpandedLogo).toBeVisible()
    const reExpandedText = await reExpandedLogo.textContent()
    expect(reExpandedText).toMatch(/Axi Quant/i)
  })
})