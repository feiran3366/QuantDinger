import { BrowserWindow, shell } from 'electron'
import path from 'path'

const FLASK_PORT = 5888

export class WindowManager {
  private mainWindow: BrowserWindow | null = null

  create(): BrowserWindow {
    this.mainWindow = new BrowserWindow({
      width: 1200,
      height: 800,
      minWidth: 800,
      minHeight: 600,
      title: 'Axi Quant',
      webPreferences: {
        preload: path.join(__dirname, '..', 'preload', 'preload.js'),
        contextIsolation: true,
        nodeIntegration: false,
      },
      show: false,
    })

    this.mainWindow.loadURL(`http://localhost:${FLASK_PORT}`)

    this.mainWindow.once('ready-to-show', () => {
      this.mainWindow?.show()
    })

    this.mainWindow.webContents.setWindowOpenHandler(({ url }) => {
      if (url.startsWith('http://') || url.startsWith('https://')) {
        shell.openExternal(url)
      }
      return { action: 'deny' }
    })

    this.mainWindow.on('close', (event) => {
      event.preventDefault()
      this.mainWindow?.hide()
    })

    return this.mainWindow
  }

  show(): void {
    if (this.mainWindow) {
      this.mainWindow.show()
      this.mainWindow.focus()
    }
  }

  hide(): void {
    this.mainWindow?.hide()
  }

  getMainWindow(): BrowserWindow | null {
    return this.mainWindow
  }

  destroy(): void {
    this.mainWindow?.destroy()
    this.mainWindow = null
  }
}