// spec: tests/e2e/layout/responsive.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Layout', () => {
  test('Layout adjusts when viewport is resized narrow and wide', async ({ loggedInPage, page }) => {
    // 1. Set wide viewport and navigate
    await page.setViewportSize({ width: 1280, height: 720 })
    await page.goto(appUrl('/agent'))
    await waitForSpinHidden(page)

    // 2. Verify sidebar is visible at wide viewport
    const sider = page.locator('.ant-layout-sider')
    await expect(sider).toBeVisible()

    // 3. Measure sidebar width at wide viewport
    const wideWidth = await sider.evaluate((el) => el.clientWidth)
    expect(wideWidth).toBeGreaterThan(150)

    // 4. Resize to narrow viewport (mobile size)
    await page.setViewportSize({ width: 375, height: 667 })
    await page.waitForTimeout(500)

    // 5. Verify content area adjusts to narrow viewport
    const content = page.locator('.ant-layout-content')
    await expect(content).toBeVisible()

    // 6. Verify page is still functional at narrow viewport
    await expect(page).toHaveURL(/#\/agent/)

    // 7. Resize back to wide viewport
    await page.setViewportSize({ width: 1280, height: 720 })
    await page.waitForTimeout(500)

    // 8. Verify sidebar is restored at wide viewport
    const restoredWidth = await sider.evaluate((el) => el.clientWidth)
    expect(restoredWidth).toBeGreaterThanOrEqual(wideWidth)

    // 9. Verify content area adjusts back to wide viewport
    await expect(content).toBeVisible()
  })
})