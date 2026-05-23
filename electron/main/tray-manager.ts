import { Tray, Menu, nativeImage, app } from 'electron'
import { WindowManager } from './window-manager'
import path from 'path'

export class TrayManager {
  private tray: Tray | null = null
  private windowManager: WindowManager

  constructor(windowManager: WindowManager) {
    this.windowManager = windowManager
  }

  create(): void {
    const iconPath = this.getIconPath()
    const icon = nativeImage.createFromPath(iconPath)

    this.tray = new Tray(icon.resize({ width: 16, height: 16 }))
    this.tray.setToolTip('Axi Quant')

    const contextMenu = Menu.buildFromTemplate([
      { label: '打开 Axi Quant', click: () => this.windowManager.show() },
      { type: 'separator' },
      { label: '退出', click: () => {
        this.windowManager.destroy()
        app.quit()
      }},
    ])

    this.tray.setContextMenu(contextMenu)

    this.tray.on('click', () => {
      this.windowManager.show()
    })
  }

  private getIconPath(): string {
    if (app.isPackaged) {
      return path.join(process.resourcesPath, 'icon.png')
    }
    return path.join(__dirname, '..', 'resources', 'icon.png')
  }

  destroy(): void {
    this.tray?.destroy()
    this.tray = null
  }
}