import { app } from 'electron'
import path from 'path'

/**
 * Ensures required data directories exist for the Electron app.
 * Stub — will be replaced with full implementation in a later task.
 */
export function ensureDataDirs(): void {
  const userDataPath = app.getPath('userData')
  const dirs = [
    path.join(userDataPath, 'flask-data'),
    path.join(userDataPath, 'logs'),
  ]
  // TODO: fs.mkdirSync for each dir with { recursive: true }
}

export function getDataPath(): string {
  return app.getPath('userData')
}

export function getFlaskDataPath(): string {
  return path.join(app.getPath('userData'), 'flask-data')
}

export function getLogsPath(): string {
  return path.join(app.getPath('userData'), 'logs')
}