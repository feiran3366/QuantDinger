// spec: tests/e2e/agent/thinking-indicator.spec.ts
// seed: tests/e2e/agent/seed.spec.ts

import { test, expect } from '../helpers'

test.describe('AI Assistant Thinking Indicator', () => {
  test('Streaming/Thinking Indicator Behavior', async ({ page, loggedInPage }) => {
    // 1. Mock the SSE chat endpoint with delayed response
    // First delay 2 seconds (thinking indicator shows), then send content
    await page.route('/api/agent/chat', async (route) => {
      // We can't do timed streaming with route.fulfill(body),
      // so use a body that includes thinking events followed by content
      const sseBody =
        'data: {"type":"thinking","data":""}\n\n' +
        'data: {"type":"content","data":"Hello"}\n\n' +
        'data: {"type":"content","data":" world! Test response."}\n\n' +
        'data: {"type":"done","data":""}\n\n' +
        'data: [DONE]\n\n'

      await route.fulfill({
        status: 200,
        contentType: 'text/event-stream',
        headers: {
          'Cache-Control': 'no-cache',
          'Connection': 'keep-alive',
        },
        body: sseBody,
      })
    })

    // 2. Send a message in the chat
    const textarea = page.locator('.input-bar textarea')
    const sendButton = page.locator('.input-bar .send-button')

    await textarea.fill('你好，测试一下')
    await sendButton.click()

    // 3. Verify user message appears
    await expect(page.locator('.message-item--user')).toBeVisible({ timeout: 10000 })

    // 4. Verify AI message appears (with or without thinking indicator briefly)
    const aiMessage = page.locator('.message-item--assistant')
    await expect(aiMessage).toBeVisible({ timeout: 10000 })

    // 5. Verify content appears in the AI message
    const messageContent = page.locator('.message-item--assistant .message-content').first()
    await expect(messageContent).toBeVisible({ timeout: 15000 })
    await expect(messageContent).toContainText('Hello')

    // 6. Verify thinking indicator is NOT visible after content arrives
    await expect(page.locator('.thinking-indicator')).not.toBeVisible()

    // 7. Verify thinking indicator only shows for assistant messages, not user messages
    const userMessage = page.locator('.message-item--user')
    await expect(userMessage).toBeVisible()
    const userThinking = userMessage.locator('.thinking-indicator')
    await expect(userThinking).not.toBeVisible()

    // 8. Verify after streaming completes: input re-enabled
    await expect(textarea).toBeEnabled({ timeout: 15000 })

    // Clean up route mock
    await page.unroute('/api/agent/chat')
  })
})