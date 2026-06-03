// spec: tests/e2e/agent/message-display.spec.ts
// seed: tests/e2e/agent/seed.spec.ts

import { test, expect } from '../helpers'

test.describe('Message Display tests', () => {
  test('User Message Alignment (Right Side)', async ({ page, loggedInPage }) => {
    const textarea = page.locator('.input-bar textarea')
    const sendButton = page.locator('.input-bar .send-button')

    // 1. Type a test message and send it
    await textarea.fill('Hello')
    await sendButton.click()

    // 2. Wait for the user message to appear
    const userMessage = page.locator('.message-item--user').first()
    await expect(userMessage).toBeVisible({ timeout: 10000 })

    // 3. Verify the user message computed style flex-direction is 'row-reverse'
    const flexDirection = await userMessage.evaluate(el => {
      return window.getComputedStyle(el).flexDirection
    })
    expect(flexDirection).toBe('row-reverse')

    // 4. Verify the user message bubble background is not transparent
    const userBubble = page.locator('.message-item--user .message-content').first()
    await expect(userBubble).toBeVisible()
    const bubbleBg = await userBubble.evaluate(el => {
      return window.getComputedStyle(el).backgroundColor
    })
    expect(bubbleBg).not.toBe('rgba(0, 0, 0, 0)')

    // 5. Verify the user message bubble border-radius contains '12px'
    const borderRadius = await userBubble.evaluate(el => {
      return window.getComputedStyle(el).borderRadius
    })
    expect(borderRadius).toContain('12px')

    // 6. Verify the user message bubble padding contains expected values
    const padding = await userBubble.evaluate(el => {
      return window.getComputedStyle(el).padding
    })
    expect(padding).toContain('10px')
    expect(padding).toContain('14px')
  })

  test('AI Message Alignment (Left Side)', async ({ page, loggedInPage }) => {
    // Mock SSE response for AI message
    await page.route('/api/agent/chat', async (route) => {
      const sseBody =
        'data: {"type":"content","data":"AI response text here"}\n\n' +
        'data: {"type":"done","data":""}\n\n' +
        'data: [DONE]\n\n'

      await route.fulfill({
        status: 200,
        contentType: 'text/event-stream',
        headers: { 'Cache-Control': 'no-cache' },
        body: sseBody,
      })
    })

    const textarea = page.locator('.input-bar textarea')
    const sendButton = page.locator('.input-bar .send-button')

    // 1. Send a message to trigger AI response
    await textarea.fill('Hello')
    await sendButton.click()

    // 2. Wait for AI message to appear
    const aiMessage = page.locator('.message-item--assistant').first()
    await expect(aiMessage).toBeVisible({ timeout: 15000 })

    // 3. Verify the AI message computed style flex-direction is 'row'
    const flexDirection = await aiMessage.evaluate(el => {
      return window.getComputedStyle(el).flexDirection
    })
    expect(flexDirection).toBe('row')

    // 4. Verify the AI message content is visible
    const aiContent = page.locator('.message-item--assistant .message-content').first()
    await expect(aiContent).toBeVisible({ timeout: 10000 })
    const hasContent = await aiContent.evaluate(el => el.innerText.trim().length > 0)
    expect(hasContent).toBeTruthy()

    // Clean up route mock
    await page.unroute('/api/agent/chat')
  })

  test('Avatar Positioning', async ({ page, loggedInPage }) => {
    // Mock SSE response
    await page.route('/api/agent/chat', async (route) => {
      const sseBody =
        'data: {"type":"content","data":"Response"}\n\n' +
        'data: {"type":"done","data":""}\n\n' +
        'data: [DONE]\n\n'

      await route.fulfill({
        status: 200,
        contentType: 'text/event-stream',
        headers: { 'Cache-Control': 'no-cache' },
        body: sseBody,
      })
    })

    const textarea = page.locator('.input-bar textarea')
    const sendButton = page.locator('.input-bar .send-button')

    // 1. Send a message
    await textarea.fill('Hello')
    await sendButton.click()

    // 2. Wait for both user and AI messages to appear
    await expect(page.locator('.message-item--user')).toBeVisible({ timeout: 10000 })
    await expect(page.locator('.message-item--assistant')).toBeVisible({ timeout: 15000 })

    // 3. Verify user avatar text content is 'U'
    const userAvatar = page.locator('.message-item--user .avatar--user').first()
    await expect(userAvatar).toBeVisible()
    await expect(userAvatar).toContainText('U')

    // 4. Verify user avatar is 32x32px
    const userAvatarSize = await userAvatar.evaluate(el => {
      const style = window.getComputedStyle(el)
      return { width: style.width, height: style.height }
    })
    expect(userAvatarSize.width).toBe('32px')
    expect(userAvatarSize.height).toBe('32px')

    // 5. Verify user avatar background is not transparent
    const userAvatarBg = await userAvatar.evaluate(el => {
      return window.getComputedStyle(el).backgroundColor
    })
    expect(userAvatarBg).not.toBe('rgba(0, 0, 0, 0)')

    // 6. Verify AI avatar text content is 'AI'
    const aiAvatar = page.locator('.message-item--assistant .avatar--assistant').first()
    await expect(aiAvatar).toBeVisible()
    await expect(aiAvatar).toContainText('AI')

    // 7. Verify AI avatar is 32x32px
    const aiAvatarSize = await aiAvatar.evaluate(el => {
      const style = window.getComputedStyle(el)
      return { width: style.width, height: style.height }
    })
    expect(aiAvatarSize.width).toBe('32px')
    expect(aiAvatarSize.height).toBe('32px')

    // 8. Verify AI avatar background is not transparent
    const aiAvatarBg = await aiAvatar.evaluate(el => {
      return window.getComputedStyle(el).backgroundColor
    })
    expect(aiAvatarBg).not.toBe('rgba(0, 0, 0, 0)')

    // Clean up route mock
    await page.unroute('/api/agent/chat')
  })

  test('Message Bubble Styling', async ({ page, loggedInPage }) => {
    // Mock SSE response
    await page.route('/api/agent/chat', async (route) => {
      const sseBody =
        'data: {"type":"content","data":"AI bubble test response"}\n\n' +
        'data: {"type":"done","data":""}\n\n' +
        'data: [DONE]\n\n'

      await route.fulfill({
        status: 200,
        contentType: 'text/event-stream',
        headers: { 'Cache-Control': 'no-cache' },
        body: sseBody,
      })
    })

    const textarea = page.locator('.input-bar textarea')
    const sendButton = page.locator('.input-bar .send-button')

    // 1. Send a message
    await textarea.fill('Hello')
    await sendButton.click()

    // 2. Wait for both messages to appear
    await expect(page.locator('.message-item--user')).toBeVisible({ timeout: 10000 })
    await expect(page.locator('.message-item--assistant')).toBeVisible({ timeout: 15000 })

    // 3. Verify user message bubble: background, padding, border-radius
    const userBubble = page.locator('.message-item--user .message-content').first()
    await expect(userBubble).toBeVisible()

    const userBubblePadding = await userBubble.evaluate(el => {
      return window.getComputedStyle(el).padding
    })
    expect(userBubblePadding).toContain('10px')
    expect(userBubblePadding).toContain('14px')

    const userBubbleRadius = await userBubble.evaluate(el => {
      return window.getComputedStyle(el).borderRadius
    })
    expect(userBubbleRadius).toContain('12px')

    // 4. Verify AI message bubble: padding
    const aiBubble = page.locator('.message-item--assistant .message-content').first()
    await expect(aiBubble).toBeVisible()

    const aiBubblePadding = await aiBubble.evaluate(el => {
      return window.getComputedStyle(el).padding
    })
    expect(aiBubblePadding).toContain('2px')

    // 5. Verify content max-width is 85%
    const maxWidth = await userBubble.evaluate(el => {
      return window.getComputedStyle(el).maxWidth
    })
    expect(maxWidth).toBe('85%')

    // Clean up route mock
    await page.unroute('/api/agent/chat')
  })
})