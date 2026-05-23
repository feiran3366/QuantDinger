import { app } from 'electron'
import path from 'path'
import fs from 'fs'

export function getAppDataDir(): string {
  return app.getPath('userData')
}

export function getDBPath(): string {
  return path.join(getAppDataDir(), 'axiquant.duckdb')
}

export function getLogsDir(): string {
  return path.join(getAppDataDir(), 'logs')
}

export function getExportsDir(): string {
  return path.join(getAppDataDir(), 'exports')
}

export function getUploadsDir(): string {
  return path.join(getAppDataDir(), 'uploads')
}

export function getResourcesDir(): string {
  if (app.isPackaged) {
    return process.resourcesPath
  }
  return path.join(app.getAppPath(), '..', 'backend_api_python')
}

export function getFlaskExecutablePath(): string {
  if (app.isPackaged) {
    return path.join(getResourcesDir(), 'axiquant-server')
  }
  return 'python'
}

export function ensureDataDirs(): void {
  const dirs = [getAppDataDir(), getLogsDir(), getExportsDir(), getUploadsDir()]
  for (const dir of dirs) {
    if (!fs.existsSync(dir)) {
      fs.mkdirSync(dir, { recursive: true })
    }
  }
}