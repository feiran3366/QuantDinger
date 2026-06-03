// spec: tests/e2e/agent/agent-chat-test-plan.md
// seed: tests/e2e/agent/seed.spec.ts

import { test, expect } from '../helpers'

test.describe('Chat Functionality', () => {
  const textareaSelector = '.input-bar textarea'
  const sendButtonSelector = '.input-bar .send-button'

  test('Send Message via Input Bar', async ({ page, loggedInPage }) => {
    // Mock SSE to avoid real backend dependency for message send behavior
    await page.route('/api/agent/chat', async (route) => {
      const sseBody =
        'data: {"type":"content","data":"Mock response"}\n\n' +
        'data: {"type":"done","data":""}\n\n' +
        'data: [DONE]\n\n'

      await route.fulfill({
        status: 200,
        contentType: 'text/event-stream',
        headers: { 'Cache-Control': 'no-cache' },
        body: sseBody,
      })
    })

    const textarea = page.locator(textareaSelector)
    const sendButton = page.locator(sendButtonSelector)

    // Verify initial state: quick actions visible, send button disabled
    await expect(page.locator('.quick-actions')).toBeVisible()
    await expect(sendButton).toBeDisabled()

    // 2. Click on the input textarea and type message
    await textarea.fill('Hello, this is a test message')

    // Verify send button becomes enabled
    await expect(sendButton).toBeEnabled()

    // 3. Click the Send button
    await sendButton.click()

    // Verify user message appears with 'U' avatar
    const userMessage = page.locator('.message-item--user').first()
    await expect(userMessage).toBeVisible({ timeout: 10000 })
    await expect(userMessage.locator('.avatar--user')).toContainText('U')
    await expect(userMessage.locator('.user-text')).toHaveText('Hello, this is a test message')

    // Verify textarea is cleared after sending
    await expect(textarea).toBeEmpty()

    // Wait for streaming to complete before sending next message
    await expect(textarea).toBeEnabled({ timeout: 15000 })

    // 4. Type another message and press Enter key
    await textarea.fill('Second message via Enter')
    await textarea.press('Enter')

    // Verify message is sent
    const secondMessage = page.locator('.message-item--user').nth(1)
    await expect(secondMessage).toBeVisible({ timeout: 10000 })
    await expect(secondMessage.locator('.user-text')).toHaveText('Second message via Enter')

    // Wait for streaming to complete
    await expect(textarea).toBeEnabled({ timeout: 15000 })

    // 5. Press Shift+Enter while typing (does NOT send)
    await textarea.fill('Line one')
    await textarea.press('Shift+Enter')

    // Verify new line is inserted (NOT sent)
    await expect(textarea).toHaveValue('Line one\n')

    // Verify message is NOT sent (still only 2 user messages)
    await expect(page.locator('.message-item--user')).toHaveCount(2)

    // Clean up route mock
    await page.unroute('/api/agent/chat')
  })

  test('Streaming Response Display', async ({ page, loggedInPage }) => {
    // Mock the SSE response for /api/agent/chat
    // The composable expects SSE format: data: {"type":"...","data":"..."}\n\n
    await page.route('/api/agent/chat', async (route) => {
      const sseBody =
        'data: {"type":"thinking","data":""}\n\n' +
        'data: {"type":"content","data":"# Analysis Report\\n\\n"}\n\n' +
        'data: {"type":"content","data":"Here is the analysis:\\n\\n"}\n\n' +
        'data: {"type":"content","data":"- Point 1: Market trends\\n"}\n\n' +
        'data: {"type":"content","data":"- Point 2: Key metrics\\n\\n"}\n\n' +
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

    const textarea = page.locator(textareaSelector)
    const sendButton = page.locator(sendButtonSelector)

    // 1. Send a message to trigger an AI response
    await textarea.fill('Analyze the market')
    await sendButton.click()

    // Verify user message appears
    await expect(page.locator('.message-item--user')).toBeVisible({ timeout: 10000 })

    // Verify AI message placeholder appears
    const aiMessage = page.locator('.message-item--assistant').first()
    await expect(aiMessage).toBeVisible({ timeout: 10000 })

    // 2. Wait for SSE response content to appear
    await expect(aiMessage.locator('.message-content')).toBeVisible({ timeout: 15000 })

    // 3. Verify content is rendered as markdown
    await expect(aiMessage.locator('.message-content')).toContainText('Analysis Report')

    // Verify send button becomes enabled again (need to type text first)
    await textarea.fill('Follow up question')
    await expect(sendButton).toBeEnabled()

    // Verify textarea is enabled
    await expect(textarea).toBeEnabled()

    // Clean up route mock
    await page.unroute('/api/agent/chat')
  })

  test('Input Bar Disabled State', async ({ page, loggedInPage }) => {
    // Mock the SSE response with delayed stream to observe disabled state
    await page.route('/api/agent/chat', async (route) => {
      const sseBody =
        'data: {"type":"thinking","data":""}\n\n' +
        'data: {"type":"content","data":"Response content"}\n\n' +
        'data: {"type":"done","data":""}\n\n' +
        'data: [DONE]\n\n'

      await route.fulfill({
        status: 200,
        contentType: 'text/event-stream',
        headers: {
          'Cache-Control': 'no-cache',
        },
        body: sseBody,
      })
    })

    const textarea = page.locator(textareaSelector)
    const sendButton = page.locator(sendButtonSelector)

    // 1. Send a message to start streaming response
    await textarea.fill('Start streaming test')
    await sendButton.click()

    // Verify input textarea becomes disabled during streaming
    await expect(textarea).toBeDisabled({ timeout: 5000 })

    // Verify send button becomes disabled during streaming
    await expect(sendButton).toBeDisabled()

    // 2. Wait for streaming to complete
    await expect(textarea).toBeEnabled({ timeout: 15000 })

    // Verify user can type and send new messages
    await textarea.fill('Second message after streaming')
    await expect(sendButton).toBeEnabled()

    // Clean up route mock
    await page.unroute('/api/agent/chat')
  })
})