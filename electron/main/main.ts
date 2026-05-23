import { app, BrowserWindow } from 'electron'
import { FlaskManager } from './flask-manager'
import { WindowManager } from './window-manager'
import { TrayManager } from './tray-manager'
import { ensureDataDirs } from './paths'
import { setupAutoUpdater } from './updater'

let flaskManager: FlaskManager
let windowManager: WindowManager
let trayManager: TrayManager

app.on('ready', async () => {
  ensureDataDirs()

  flaskManager = new FlaskManager()
  try {
    await flaskManager.start()
  } catch (err) {
    console.error('Failed to start Flask:', err)
    app.quit()
    return
  }

  windowManager = new WindowManager()
  windowManager.create()

  trayManager = new TrayManager(windowManager)
  trayManager.create()

  setupAutoUpdater()
})

app.on('window-all-closed', () => {
  // Don't quit on window close — keep running in tray
})

app.on('before-quit', () => {
  flaskManager?.stop()
})

app.on('activate', () => {
  windowManager?.show()
})