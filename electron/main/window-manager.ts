import { BrowserWindow } from 'electron'

/**
 * Manages the main Electron browser window.
 * Stub — will be replaced with full implementation in a later task.
 */
export class WindowManager {
  private win: BrowserWindow | null = null

  create(): void {
    // TODO: create BrowserWindow with proper config, load Vue frontend URL
  }

  show(): void {
    if (this.win) {
      this.win.show()
    }
  }

  hide(): void {
    if (this.win) {
      this.win.hide()
    }
  }

  getWindow(): BrowserWindow | null {
    return this.win
  }
}