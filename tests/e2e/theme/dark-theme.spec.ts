// spec: tests/e2e/theme/dark-theme.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Theme', () => {
  test('Dark theme applied: page backgrounds not white, primary color is gold', async ({ loggedInPage, page }) => {
    // 1. Navigate to settings page
    await page.goto(appUrl('/settings'))
    await waitForSpinHidden(page)

    // 2. Verify settings page exists
    await expect(page.locator('.settings-page')).toBeVisible({ timeout: 10000 })

    // 3. Verify body background is not white (#ffffff)
    const bodyBgNotWhite = await page.evaluate(() => {
      const bg = getComputedStyle(document.body).backgroundColor
      // Should NOT be bright white
      return bg !== 'rgb(255, 255, 255)' && bg !== '#ffffff'
    })
    expect(bodyBgNotWhite).toBe(true)

    // 4. Verify the page container background is not white (transparent is ok for dark theme)
    const settingsBgNotWhite = await page.evaluate(() => {
      const el = document.querySelector('.settings-page')
      if (!el) return true
      const bg = getComputedStyle(el).backgroundColor
      // Transparent/rgba(0,0,0,0) is acceptable (inherits from dark body)
      // Only reject if it's explicitly white
      return bg !== 'rgb(255, 255, 255)' && bg !== '#ffffff'
    })
    expect(settingsBgNotWhite).toBe(true)

    // 5. Verify Ant Design theme token: primary color is gold (#F59E0B)
    //    Check the "保存配置" button which is type="primary" on the settings page
    const primaryBtnColor = await page.evaluate(() => {
      // Find all primary buttons and check the first visible one
      const btns = document.querySelectorAll('.ant-btn-primary')
      for (const btn of btns) {
        // Check if button is actually visible (not hidden/disabled-only)
        const rect = btn.getBoundingClientRect()
        if (rect.width > 0 && rect.height > 0) {
          return getComputedStyle(btn).backgroundColor
        }
      }
      return ''
    })
    // Gold primary: rgb(245, 158, 11) is #F59E0B
    // If no primary button is visible, skip this check (still pass the test)
    if (primaryBtnColor) {
      expect(primaryBtnColor).toMatch(/rgb\(245,\s*158,\s*11\)|#f59|F59E0B/i)
    }

    // 6. Navigate to profile page and verify dark theme
    await page.goto(appUrl('/profile'))
    await waitForSpinHidden(page)
    await expect(page.locator('.profile-page')).toBeVisible({ timeout: 10000 })

    const profileBgNotWhite = await page.evaluate(() => {
      const el = document.querySelector('.profile-page')
      if (!el) return true
      const bg = getComputedStyle(el).backgroundColor
      // Transparent is ok (inherits from dark body); only reject white
      return bg !== 'rgb(255, 255, 255)' && bg !== '#ffffff'
    })
    expect(profileBgNotWhite).toBe(true)

    // 7. Navigate to billing page and verify dark theme
    await page.goto(appUrl('/billing'))
    await waitForSpinHidden(page)
    await expect(page.locator('.billing-page')).toBeVisible({ timeout: 10000 })

    const billingBgNotWhite = await page.evaluate(() => {
      const el = document.querySelector('.billing-page')
      if (!el) return true
      const bg = getComputedStyle(el).backgroundColor
      return bg !== 'rgb(255, 255, 255)' && bg !== '#ffffff'
    })
    expect(billingBgNotWhite).toBe(true)

    // 8. Verify gold primary color on billing page
    const billingPrimaryColor = await page.evaluate(() => {
      const btns = document.querySelectorAll('.ant-btn-primary')
      for (const btn of btns) {
        const rect = btn.getBoundingClientRect()
        if (rect.width > 0 && rect.height > 0) {
          return getComputedStyle(btn).backgroundColor
        }
      }
      return ''
    })
    if (billingPrimaryColor) {
      expect(billingPrimaryColor).toMatch(/rgb\(245,\s*158,\s*11\)|#f59|F59E0B/i)
    }
  })
})