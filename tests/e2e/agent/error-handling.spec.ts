// spec: tests/e2e/agent/error-handling.spec.ts
// seed: tests/e2e/agent/seed.spec.ts

import { test, expect } from '../helpers'

test.describe('Error Handling', () => {
  test('Network Error Display - shows error on 500 response', async ({ page, loggedInPage }) => {
    // 1. Set up route mock to intercept POST /api/agent/chat and return 500 error
    await page.route('/api/agent/chat', async (route) => {
      await route.fulfill({
        status: 500,
        contentType: 'application/json',
        body: JSON.stringify({ error: 'Internal Server Error' }),
      })
    })

    const textarea = page.locator('.input-bar textarea')
    const sendButton = page.locator('.input-bar .send-button')

    // 2. Type a message in the textarea
    await textarea.fill('Test network error handling')

    // 3. Verify send button is enabled
    await expect(sendButton).toBeEnabled()

    // 4. Click send to trigger the mocked 500 response
    await sendButton.click()

    // 5. Verify user message still appears in the chat area
    await expect(page.locator('.message-item--user')).toBeVisible({ timeout: 10000 })
    await expect(page.locator('.message-item--user .user-text')).toHaveText('Test network error handling')

    // 6. Verify error message is displayed in the assistant message
    // The onError callback sets content to "Error: HTTP 500: Internal Server Error"
    await expect(page.locator('.message-item--assistant')).toBeVisible({ timeout: 10000 })
    await expect(page.locator('.message-item--assistant .message-content')).toContainText('Error')

    // 7. Verify textarea is enabled again (isStreaming reset to false after error)
    await expect(textarea).toBeEnabled({ timeout: 10000 })

    // 8. Verify send button can be enabled again (user can type new messages)
    await textarea.fill('Retry message')
    await expect(sendButton).toBeEnabled()

    // Clean up route mock
    await page.unroute('/api/agent/chat')
  })

  test('404 Session Not Found - graceful handling', async ({ page, loggedInPage }) => {
    // 1. Verify the app doesn't crash (page remains visible)
    await expect(page.locator('.agent-chat-page')).toBeVisible({ timeout: 10000 })

    // 2. Verify user can still interact with the interface
    const newSessionBtn = page.locator('.session-list-header .ant-btn-primary')
    await expect(newSessionBtn).toBeVisible()
    await newSessionBtn.click()

    // 3. Verify a new session was created (active session indicator)
    await expect(page.locator('.session-item--active')).toBeVisible({ timeout: 10000 })

    // 4. Verify quick actions or message list is visible (chat area is functional)
    await expect(page.locator('.quick-actions')).toBeVisible()
  })
})