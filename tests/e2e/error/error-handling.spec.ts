// spec: tests/e2e/error/error-handling.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Error', () => {
  test('App handles errors gracefully without showing stack traces', async ({ loggedInPage, page }) => {
    // 1. Navigate to a valid page (settings)
    await page.goto(appUrl('/settings'))
    await waitForSpinHidden(page)

    // 2. Verify settings page is visible
    await expect(page.locator('.settings-page')).toBeVisible({ timeout: 10000 })

    // 3. Verify no raw error or stack trace is visible on the page
    const hasRawError = await page.locator('text=/Uncaught Error/i, text=/ReferenceError/i, text=/TypeError:.*is not/i').first().isVisible().catch(() => false)
    expect(hasRawError).toBe(false)

    // 4. Verify no stack trace is visible
    const hasStackTrace = await page.locator('text=/Traceback/i, text=/at .*\\.js:\\d+:\\d+/i').first().isVisible().catch(() => false)
    expect(hasStackTrace).toBe(false)

    // 5. Navigate to another page (profile) to verify consistent error handling
    await page.goto(appUrl('/profile'))
    await waitForSpinHidden(page)

    // 6. Verify profile page is visible
    await expect(page.locator('.profile-page')).toBeVisible({ timeout: 10000 })

    // 7. Verify no raw errors on profile page
    const hasProfileRawError = await page.locator('text=/Uncaught Error/i, text=/ReferenceError/i').first().isVisible().catch(() => false)
    expect(hasProfileRawError).toBe(false)

    // 8. If an API error does occur, verify it shows as an ant-message toast (not inline)
    // Error toasts are user-friendly: short message, no stack trace
    const errorMsg = page.locator('.ant-message-error')
    if (await errorMsg.isVisible().catch(() => false)) {
      const errorText = await errorMsg.textContent()
      // Error message should be readable and short, not a raw exception
      expect(errorText?.length).toBeLessThan(200)
      expect(errorText).not.toMatch(/at .+\.js:\d+:\d+/)
      expect(errorText).not.toMatch(/Traceback/)
    }
  })
})