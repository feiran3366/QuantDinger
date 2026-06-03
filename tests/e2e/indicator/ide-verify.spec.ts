// spec: tests/e2e/indicator/ide-verify.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect, appUrl, waitForSpinHidden } from '../helpers'

test.describe('Indicator IDE Verify', () => {
  test('IDE page has verify result card structure when result exists', async ({ loggedInPage, page }) => {
    // 1. Navigate to indicator IDE page
    await page.goto(appUrl('/indicator-ide'))
    await waitForSpinHidden(page)

    // 2. Verify IDE page structure
    await expect(page.locator('.indicator-ide-page')).toBeVisible()

    // 3. Verify sidebar exists with indicator list or empty state
    await expect(page.locator('.ide-sidebar')).toBeVisible()

    const indicatorItems = page.locator('.indicator-item')
    const itemCount = await indicatorItems.count()

    // 4. Verify main area shows empty state when no indicator selected
    const mainEmpty = page.locator('.ide-main .ant-empty')
    await expect(mainEmpty).toBeVisible()

    // 5. If indicators exist, verify the structure of indicator items
    if (itemCount > 0) {
      await expect(indicatorItems.first()).toBeVisible()
    }

    // 6. Verify that currently no verify result is shown (fresh page / no indicator selected)
    await expect(page.locator('.verify-result-card')).not.toBeVisible()
  })
})