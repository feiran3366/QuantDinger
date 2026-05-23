import { Tray } from 'electron'
import { WindowManager } from './window-manager'

/**
 * Manages the system tray icon and menu.
 * Stub — will be replaced with full implementation in a later task.
 */
export class TrayManager {
  private tray: Tray | null = null
  private windowManager: WindowManager

  constructor(windowManager: WindowManager) {
    this.windowManager = windowManager
  }

  create(): void {
    // TODO: create Tray with icon, build context menu (Show, Hide, Quit)
  }

  destroy(): void {
    if (this.tray) {
      this.tray.destroy()
      this.tray = null
    }
  }
}