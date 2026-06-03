import { test as base, expect } from '@playwright/test'

const BASE_URL = 'http://localhost:8889'

type Fixtures = {
  loggedInPage: void
}

export const test = base.extend<Fixtures>({
  loggedInPage: async ({ page }, use) => {
    // Login via API to get token, then inject into localStorage
    // This avoids rate limiting issues with form-based login
    const response = await page.request.post('http://localhost:5888/api/auth/login', {
      data: { username: 'admin', password: '123456' },
    })
    const body = await response.json()
    if (body.code !== 1) {
      throw new Error(`Login failed: ${body.msg}`)
    }
    const token = body.data.token

    // Set token in localStorage and navigate to agent page
    await page.goto(`${BASE_URL}/#/user/login`)
    await page.evaluate((t) => localStorage.setItem('token', t), token)
    await page.goto(`${BASE_URL}/#/agent`)
    await page.waitForSelector('.agent-chat-page', { timeout: 15000 })
    await use()
  },
})

export { expect }

export function appUrl(path: string): string {
  return `${BASE_URL}/#${path}`
}

export async function clearAuth(page: import('@playwright/test').Page): Promise<void> {
  await page.evaluate(() => localStorage.removeItem('token'))
}

export async function setAuth(page: import('@playwright/test').Page, token: string): Promise<void> {
  await page.evaluate((t) => localStorage.setItem('token', t), token)
}

export async function waitForSpinHidden(page: import('@playwright/test').Page): Promise<void> {
  const spin = page.locator('.ant-spin-spinning')
  try {
    if (await spin.isVisible({ timeout: 3000 }).catch(() => false)) {
      await spin.waitFor({ state: 'hidden', timeout: 30000 })
    }
  } catch {
    // Spinner may persist on some pages due to slow API — continue anyway
  }
}

export async function ensureAuthenticated(page: import('@playwright/test').Page): Promise<void> {
  // If redirected to login page, re-authenticate and navigate to a valid page first
  // so Vue Router picks up the new token
  if (page.url().includes('/user/login')) {
    const response = await page.request.post('http://localhost:5888/api/auth/login', {
      data: { username: 'admin', password: '123456' },
    })
    const body = await response.json()
    if (body.code !== 1) {
      throw new Error(`Re-login failed: ${body.msg}`)
    }
    const token = body.data.token
    await page.evaluate((t) => localStorage.setItem('token', t), token)
    // Navigate to agent page to trigger Vue Router auth check, then the test
    // can navigate to its target page
    await page.goto(`${BASE_URL}/#/agent`)
    await page.waitForSelector('.agent-chat-page', { timeout: 15000 })
  }
}

export async function navigateAuth(page: import('@playwright/test').Page, path: string): Promise<void> {
  // Navigate to the given path, then handle auth recovery if redirected to login.
  // This is a one-call replacement for: page.goto(appUrl(path)); ensureAuthenticated; re-navigate
  await page.goto(appUrl(path))
  if (page.url().includes('/user/login')) {
    // Re-authenticate
    const response = await page.request.post('http://localhost:5888/api/auth/login', {
      data: { username: 'admin', password: '123456' },
    })
    const body = await response.json()
    if (body.code !== 1) {
      throw new Error(`Re-login failed: ${body.msg}`)
    }
    const token = body.data.token
    await page.evaluate((t) => localStorage.setItem('token', t), token)
    // Navigate to agent first to let Vue Router accept the token
    await page.goto(`${BASE_URL}/#/agent`)
    await page.waitForSelector('.agent-chat-page', { timeout: 15000 })
    // Now navigate to the target page
    await page.goto(appUrl(path))
  }
}

export async function dismissMessage(page: import('@playwright/test').Page): Promise<void> {
  const msg = page.locator('.ant-message')
  if (await msg.isVisible()) {
    await msg.waitFor({ state: 'hidden', timeout: 5000 })
  }
}