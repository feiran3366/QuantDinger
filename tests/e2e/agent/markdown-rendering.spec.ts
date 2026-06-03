// spec: tests/e2e/agent/markdown-rendering.spec.ts
// seed: tests/e2e/seed.spec.ts

import { test, expect } from '../helpers'

// Rich markdown content for the mock SSE endpoint
const MARKDOWN_CONTENT = [
  '# Strategy Analysis Report',
  '',
  '## Overview',
  '',
  'This report analyzes the performance of the `MACD Crossover` strategy on A-share market data.',
  '',
  '## Key Findings',
  '',
  '- Annualized return: **15.3%**',
  '- Max drawdown: `-8.2%`',
  '- Sharpe ratio: **1.85**',
  '- Win rate: 62.4%',
  '',
  '### Code Example',
  '',
  '```python',
  'def initialize(context):',
  '    context.stock = "000001.SZ"',
  '    context.period = 12',
  '',
  'def handle_data(context, data):',
  '    price = data[context.stock].close',
  '    if price > context.period:',
  '        order(context.stock, 100)',
  '```',
  '',
  '## Performance Metrics',
  '',
  '| Metric | Value | Benchmark |',
  '|--------|-------|-----------|',
  '| Return | 15.3% | 8.1% |',
  '| Drawdown | -8.2% | -12.5% |',
  '| Sharpe | 1.85 | 0.92 |',
  '',
  '> **Note:** Past performance does not guarantee future results.',
  '> Always conduct your own research before trading.',
  '',
  'For more details, see the [full documentation](https://example.com/docs).',
].join('\n')

test.describe('AI Assistant Markdown Rendering', () => {
  test('AI Response Markdown Rendering', async ({ page, loggedInPage }) => {
    // 1. Mock the /api/agent/chat SSE endpoint
    // Build SSE body: content event with full markdown, then done + [DONE]
    // The composable expects: data: {"type":"content","data":"..."}\n\n
    // We send the entire markdown content as a single content event
    const escaped = MARKDOWN_CONTENT.replace(/\\/g, '\\\\').replace(/"/g, '\\"').replace(/\n/g, '\\n')
    const sseBody =
      `data: {"type": "content", "data": "${escaped}"}\n\n` +
      'data: {"type": "done", "data": ""}\n\n' +
      'data: [DONE]\n\n'

    await page.route('/api/agent/chat', async (route) => {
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

    // 2. Type a message and send it
    const textarea = page.locator('.input-bar textarea')
    const sendButton = page.locator('.input-bar .send-button')

    await textarea.fill('Analyze MACD Crossover strategy')
    await expect(sendButton).toBeEnabled()
    await sendButton.click()

    // 3. Wait for the assistant message to appear with rendered markdown
    const assistantMessage = page.locator('.message-item--assistant .message-content')
    await expect(assistantMessage).toBeVisible({ timeout: 15000 })

    // 4. Verify heading elements are rendered
    // Wait for markdown to fully render
    await page.waitForTimeout(2000)

    const renderedContent = page.locator('.message-item--assistant .message-content')

    // Verify H1 heading is rendered
    const h1 = renderedContent.locator('h1')
    await expect(h1).toBeVisible({ timeout: 10000 })
    await expect(h1).toHaveText('Strategy Analysis Report')

    // Verify H2 heading is rendered
    const h2 = renderedContent.locator('h2').first()
    await expect(h2).toBeVisible()
    await expect(h2).toHaveText('Overview')

    // 5. Verify code block is rendered
    const codeBlock = renderedContent.locator('pre').first()
    await expect(codeBlock).toBeVisible({ timeout: 5000 })

    // 6. Verify list items are rendered
    const listItems = renderedContent.locator('ul li')
    await expect(listItems.first()).toBeVisible({ timeout: 5000 })

    // 7. Verify table is rendered
    const table = renderedContent.locator('table')
    await expect(table).toBeVisible({ timeout: 5000 })
    const headers = table.locator('th')
    await expect(headers).toHaveCount(3)

    // 8. Verify blockquote is rendered
    const blockquote = renderedContent.locator('blockquote')
    await expect(blockquote).toBeVisible({ timeout: 5000 })

    // 9. Verify link is rendered
    const link = renderedContent.locator('a')
    await expect(link).toBeVisible({ timeout: 5000 })

    // 10. Verify inline code is rendered
    const inlineCode = renderedContent.locator('p code, li code')
    await expect(inlineCode.first()).toBeVisible({ timeout: 5000 })

    // Clean up route mock
    await page.unroute('/api/agent/chat')
  })
})