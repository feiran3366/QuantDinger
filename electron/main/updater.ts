import { autoUpdater } from 'electron-updater'
import { dialog } from 'electron'

export function setupAutoUpdater(): void {
  autoUpdater.autoDownload = false
  autoUpdater.autoInstallOnAppQuit = true

  autoUpdater.on('update-available', (info) => {
    dialog.showMessageBox({
      type: 'info',
      title: '发现新版本',
      message: `Axi Quant ${info.version} 可用，是否立即更新？`,
      buttons: ['更新', '稍后'],
    }).then(({ response }) => {
      if (response === 0) {
        autoUpdater.downloadUpdate()
      }
    })
  })

  autoUpdater.on('update-downloaded', () => {
    autoUpdater.quitAndInstall()
  })

  autoUpdater.on('error', (err) => {
    console.error('Auto-updater error:', err)
  })

  setTimeout(() => {
    autoUpdater.checkForUpdates().catch(() => {})
  }, 60000)

  setInterval(() => {
    autoUpdater.checkForUpdates().catch(() => {})
  }, 86400000)
}