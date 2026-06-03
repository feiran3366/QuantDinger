// spec: tests/e2e/agent/agent-chat-test-plan.md
// seed: tests/e2e/agent/seed.spec.ts

import { test } from '@playwright/test';

test('seed', async ({ page }) => {
  // Set token before navigation to bypass auth guard
  await page.addInitScript(() => {
    window.localStorage.setItem('token', 'test-token-for-seed');
  });

  // Navigate using hash-based routing (Vue Router hash mode)
  await page.goto('http://localhost:8889/#/agent');

  // Wait for the quick actions container to be visible (empty chat state)
  await page.waitForSelector('.quick-actions', { state: 'visible', timeout: 10000 });
});
