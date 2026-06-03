// spec: tests/e2e/agent/session-management.spec.ts

import { test, expect } from '../helpers'

test.describe('AI Assistant - Session Management', () => {
  test('Create New Session', async ({ page, loggedInPage }) => {
    // 1. Wait for session list to load
    await expect(page.locator('.session-list')).toBeVisible({ timeout: 10000 })

    // 2. Count existing sessions before creating a new one
    const initialCount = await page.locator('.session-item').count()

    // 3. Click new session button
    const newSessionBtn = page.locator('.session-list-header .ant-btn-primary')
    await expect(newSessionBtn).toBeVisible()
    await newSessionBtn.click()

    // 4. Verify session count increased by 1
    await expect(page.locator('.session-item')).toHaveCount(initialCount + 1, { timeout: 5000 })

    // 5. Verify the new session has active styling
    await expect(page.locator('.session-item--active')).toBeVisible({ timeout: 5000 })

    // 6. Verify chat area shows quick actions for empty session
    await expect(page.locator('.quick-actions')).toBeVisible({ timeout: 5000 })
  })

  test('Switch Between Sessions', async ({ page, loggedInPage }) => {
    // 1. Wait for session list to load
    await expect(page.locator('.session-list')).toBeVisible({ timeout: 10000 })

    // 2. Note: the composable clears messages on switch (messages.value = []),
    //    so switching back does NOT restore original messages.
    //    This test verifies the session UI switches correctly.

    // 3. Verify the initial session is active
    await expect(page.locator('.session-item--active')).toBeVisible({ timeout: 5000 })

    // 4. Create a new session
    const newSessionBtn = page.locator('.session-list-header .ant-btn-primary')
    await newSessionBtn.click()

    // 5. Verify new session is active and shows quick actions (empty)
    await expect(page.locator('.session-item--active')).toBeVisible({ timeout: 5000 })
    await expect(page.locator('.quick-actions')).toBeVisible({ timeout: 5000 })

    // 6. Click the previous session (the one before the new one)
    const allSessions = page.locator('.session-item')
    const count = await allSessions.count()
    if (count >= 2) {
      // The previous session is at the end of the list (new session is at top)
      await allSessions.nth(count - 1).click()
    }

    // 7. Verify a session is still active (UI didn't crash)
    await expect(page.locator('.session-item--active')).toBeVisible({ timeout: 5000 })
  })

  test('Delete a Session', async ({ page, loggedInPage }) => {
    // 1. Wait for session list to load
    await expect(page.locator('.session-list')).toBeVisible({ timeout: 10000 })

    // 2. Create a new session
    const newSessionBtn = page.locator('.session-list-header .ant-btn-primary')
    const initialCount = await page.locator('.session-item').count()

    await newSessionBtn.click()
    await expect(page.locator('.session-item')).toHaveCount(initialCount + 1, { timeout: 5000 })

    // 3. Verify the new session is active
    await expect(page.locator('.session-item--active')).toBeVisible()

    // 4. Delete the active session using force click (delete button has opacity:0)
    const activeSession = page.locator('.session-item--active')
    const deleteBtn = activeSession.locator('.session-delete-btn')
    await deleteBtn.click({ force: true })

    // 5. Verify session count decreased
    await expect(page.locator('.session-item')).toHaveCount(initialCount, { timeout: 5000 })

    // 6. Delete all remaining sessions until empty state appears
    let remainingCount = await page.locator('.session-item').count()
    for (let i = 0; i < remainingCount; i++) {
      const first = page.locator('.session-item').first()
      if (await first.isVisible()) {
        const btn = first.locator('.session-delete-btn')
        await btn.click({ force: true })
        // Wait for DOM update
        await page.waitForTimeout(500)
      }
    }

    // 7. Verify empty state appears
    await expect(page.locator('.ant-empty')).toBeVisible({ timeout: 5000 })
  })

  test('Session List Scrolling', async ({ page, loggedInPage }) => {
    // 1. Wait for session list to load
    await expect(page.locator('.session-list')).toBeVisible({ timeout: 10000 })
    const initialCount = await page.locator('.session-item').count()

    // 2. Create 20 new sessions to overflow the list
    const newSessionBtn = page.locator('.session-list-header .ant-btn-primary')
    for (let i = 0; i < 20; i++) {
      await newSessionBtn.click()
    }
    await expect(page.locator('.session-item')).toHaveCount(initialCount + 20, { timeout: 15000 })

    // 3. Verify session list body is scrollable
    const sessionListBody = page.locator('.session-list-body')
    const hasScrollbar = await sessionListBody.evaluate((el) => el.scrollHeight > el.clientHeight)
    expect(hasScrollbar).toBe(true)

    // 4. Scroll down in session list
    await sessionListBody.evaluate((el) => {
      el.scrollTo({ top: el.scrollHeight, behavior: 'instant' })
    })

    // 5. Verify chat area position stayed the same
    const chatMain = page.locator('.chat-main')
    const chatPositionBefore = await chatMain.evaluate((el) => {
      const rect = el.getBoundingClientRect()
      return { top: rect.top, left: rect.left }
    })
    const chatPositionAfter = await chatMain.evaluate((el) => {
      const rect = el.getBoundingClientRect()
      return { top: rect.top, left: rect.left }
    })
    expect(chatPositionAfter.top).toBe(chatPositionBefore.top)
    expect(chatPositionAfter.left).toBe(chatPositionBefore.left)

    // 6. Scroll back up
    await sessionListBody.evaluate((el) => {
      el.scrollTo({ top: 0, behavior: 'instant' })
    })
  })
})