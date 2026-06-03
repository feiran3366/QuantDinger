// spec: tests/e2e/agent/quick-actions.spec.ts
// seed: tests/e2e/agent/seed.spec.ts

import { test, expect } from '../helpers'

test.describe('Quick Actions', () => {
  test('Quick Actions Display and Interaction', async ({ page, loggedInPage }) => {
    // 1. Verify the quick actions container is visible
    const quickActions = page.locator('.quick-actions')
    await expect(quickActions).toBeVisible({ timeout: 10000 })

    // 2. Verify quick action cards are visible
    const cards = page.locator('.quick-action-card')
    const cardCount = await cards.count()
    expect(cardCount).toBeGreaterThanOrEqual(1)

    // 3. Verify card labels are visible
    const labels = page.locator('.quick-action-label')
    const labelCount = await labels.count()
    expect(labelCount).toBeGreaterThanOrEqual(1)

    // 4. Click the first quick action card
    const firstCard = cards.first()
    await firstCard.click()

    // 5. Verify user message appears in chat (the prompt was sent)
    await expect(page.locator('.message-item--user')).toBeVisible({ timeout: 10000 })

    // 6. Verify the quick actions container disappears after clicking
    await expect(quickActions).not.toBeVisible()
  })

  test('Quick Actions Grid Layout', async ({ page, loggedInPage }) => {
    const quickActions = page.locator('.quick-actions')
    await expect(quickActions).toBeVisible({ timeout: 10000 })

    // 1. Verify the grid container exists
    const grid = page.locator('.quick-actions-grid')
    await expect(grid).toBeVisible()

    // 2. Verify each card contains icon, label, and description
    const cards = page.locator('.quick-action-card')
    const cardCount = await cards.count()
    expect(cardCount).toBeGreaterThanOrEqual(1)

    for (let i = 0; i < Math.min(cardCount, 6); i++) {
      const card = cards.nth(i)
      // Verify icon element exists
      await expect(card.locator('.quick-action-icon')).toBeVisible()
      // Verify label element exists
      await expect(card.locator('.quick-action-label')).toBeVisible()
      // Verify description element exists
      await expect(card.locator('.quick-action-desc')).toBeVisible()
    }
  })
})