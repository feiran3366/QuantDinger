# Phase 5: Electron Desktop APP Packaging Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create an Electron shell that wraps the Axi Quant backend + frontend into a desktop app. Electron manages the window, system tray, Flask subprocess, and auto-updates — no business logic in Electron.

**Architecture:** Electron main process spawns Flask as a child process (Python executable via PyInstaller or system Python), waits for health check, then loads the Vue 3 frontend in a BrowserWindow. Close button minimizes to tray, tray menu offers quit.

**Tech Stack:** Electron 33, TypeScript, electron-builder, electron-updater, PyInstaller (for Flask packaging)

**Prerequisite:** Phase 1A–4 complete on branch `feat/phase1a-duckdb-migration`.

---

## Task 1: Electron Project Skeleton

**Files:**
- Create: `electron/package.json`
- Create: `electron/tsconfig.json`
- Create: `electron/main/main.ts`
- Create: `electron/preload/preload.ts`
- Create: `electron/resources/icon.png`

- [ ] **Step 1: Create electron directory and package.json**

```bash
cd /Users/ericlee/workspace/QuantDinger
mkdir -p electron/main electron/preload electron/resources
```

`electron/package.json`:
```json
{
  "name": "axiquant",
  "version": "1.0.0",
  "description": "Axi Quant — AI Trading Assistant",
  "main": "dist/main/main.js",
  "scripts": {
    "dev": "tsc && electron .",
    "build": "tsc",
    "pack": "electron-builder --dir",
    "dist": "electron-builder",
    "dist:mac": "electron-builder --mac",
    "dist:win": "electron-builder --win",
    "dist:linux": "electron-builder --linux"
  },
  "dependencies": {
    "electron-updater": "^6.3.9"
  },
  "devDependencies": {
    "electron": "^33.0.0",
    "electron-builder": "^25.1.8",
    "typescript": "^5.7.0",
    "@types/node": "^22.0.0"
  }
}
```

- [ ] **Step 2: Create tsconfig.json**

`electron/tsconfig.json`:
```json
{
  "compilerOptions": {
    "target": "ES2020",
    "module": "commonjs",
    "moduleResolution": "node",
    "outDir": "dist",
    "rootDir": ".",
    "strict": true,
    "esModuleInterop": true,
    "resolveJsonModule": true,
    "declaration": false,
    "sourceMap": true
  },
  "include": ["main/**/*.ts", "preload/**/*.ts"]
}
```

- [ ] **Step 3: Create main.ts — Electron entry point**

`electron/main/main.ts`:
```typescript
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
  // Don't quit — minimize to tray instead
  // macOS: keep running in dock/tray
})

app.on('before-quit', () => {
  flaskManager?.stop()
})

app.on('activate', () => {
  windowManager?.show()
})
```

- [ ] **Step 4: Create preload.ts**

`electron/preload/preload.ts`:
```typescript
import { contextBridge } from 'electron'

contextBridge.exposeInMainWorld('axiquant', {
  platform: process.platform,
  versions: {
    node: process.versions.node,
    chrome: process.versions.chrome,
    electron: process.versions.electron,
  },
})
```

- [ ] **Step 5: Create placeholder icon.png**

Create a simple 256x256 icon or use a placeholder. For now, copy a default icon or create a simple one.

- [ ] **Step 6: Install dependencies**

```bash
cd /Users/ericlee/workspace/QuantDinger/electron && pnpm install
```

- [ ] **Step 7: Commit**

```bash
cd /Users/ericlee/workspace/QuantDinger && git add electron/ && git commit -m "feat: create Electron project skeleton"
```

---

## Task 2: FlaskManager + WindowManager

**Files:**
- Create: `electron/main/flask-manager.ts`
- Create: `electron/main/window-manager.ts`
- Create: `electron/main/paths.ts`

- [ ] **Step 1: Create paths.ts**

`electron/main/paths.ts`:
```typescript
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
  // In production: process.resourcesPath points to the resources directory
  // In dev: use the backend_api_python directory
  if (app.isPackaged) {
    return process.resourcesPath
  }
  return path.join(app.getAppPath(), '..', 'backend_api_python')
}

export function getFlaskExecutablePath(): string {
  if (app.isPackaged) {
    // Production: axiquant-server binary bundled in resources
    return path.join(getResourcesDir(), 'axiquant-server')
  }
  // Development: use system Python to run Flask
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
```

- [ ] **Step 2: Create flask-manager.ts**

`electron/main/flask-manager.ts`:
```typescript
import { ChildProcess, spawn } from 'child_process'
import { app } from 'electron'
import { getFlaskExecutablePath, getAppDataDir, getResourcesDir } from './paths'

const FLASK_PORT = 5000
const HEALTH_CHECK_INTERVAL = 500  // ms
const MAX_HEALTH_CHECKS = 60       // 30s timeout

export class FlaskManager {
  private flaskProcess: ChildProcess | null = null
  private port: number = FLASK_PORT

  async start(): Promise<void> {
    const dataDir = getAppDataDir()
    const pythonPath = getFlaskExecutablePath()

    console.log(`Starting Flask: ${pythonPath}, dataDir=${dataDir}`)

    const args = app.isPackaged
      ? ['--port', this.port.toString(), '--data-dir', dataDir]
      : ['-m', 'app', '--port', this.port.toString()]

    this.flaskProcess = spawn(pythonPath, args, {
      cwd: app.isPackaged ? undefined : getResourcesDir(),
      env: {
        ...process.env,
        AXIQUANT_DATA_DIR: dataDir,
        FLASK_PORT: this.port.toString(),
      },
      stdio: ['pipe', 'pipe', 'pipe'],
    })

    this.flaskProcess.stdout?.on('data', (data: Buffer) => {
      console.log(`[Flask] ${data.toString().trim()}`)
    })

    this.flaskProcess.stderr?.on('data', (data: Buffer) => {
      console.error(`[Flask] ${data.toString().trim()}`)
    })

    this.flaskProcess.on('exit', (code) => {
      console.log(`Flask process exited with code ${code}`)
    })

    await this.waitForHealth()
  }

  private async waitForHealth(): Promise<void> {
    for (let i = 0; i < MAX_HEALTH_CHECKS; i++) {
      try {
        const response = await fetch(`http://localhost:${this.port}/api/health`)
        if (response.ok) {
          console.log('Flask is ready')
          return
        }
      } catch {
        // Flask not yet ready
      }
      await new Promise(resolve => setTimeout(resolve, HEALTH_CHECK_INTERVAL))
    }
    throw new Error('Flask failed to start within 30s timeout')
  }

  stop(): void {
    if (this.flaskProcess) {
      this.flaskProcess.kill('SIGTERM')
      this.flaskProcess = null
    }
  }
}
```

- [ ] **Step 3: Create window-manager.ts**

`electron/main/window-manager.ts`:
```typescript
import { BrowserWindow, shell } from 'electron'
import path from 'path'

const FLASK_PORT = 5000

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
      show: false, // Show after Flask is ready
    })

    // Load the Vue 3 frontend from Flask
    this.mainWindow.loadURL(`http://localhost:${FLASK_PORT}`)

    // Show window once content is loaded
    this.mainWindow.once('ready-to-show', () => {
      this.mainWindow?.show()
    })

    // Open external links in default browser (not in Electron window)
    this.mainWindow.webContents.setWindowOpenHandler(({ url }) => {
      if (url.startsWith('http://') || url.startsWith('https://')) {
        shell.openExternal(url)
      }
      return { action: 'deny' }
    })

    // Close button → hide window (minimize to tray), don't quit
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
```

- [ ] **Step 4: Build and verify TypeScript compiles**

```bash
cd /Users/ericlee/workspace/QuantDinger/electron && pnpm run build
```

- [ ] **Step 5: Commit**

```bash
cd /Users/ericlee/workspace/QuantDinger && git add electron/ && git commit -m "feat: add FlaskManager, WindowManager, paths for Electron"
```

---

## Task 3: TrayManager + AutoUpdater

**Files:**
- Create: `electron/main/tray-manager.ts`
- Create: `electron/main/updater.ts`

- [ ] **Step 1: Create tray-manager.ts**

`electron/main/tray-manager.ts`:
```typescript
import { Tray, Menu, nativeImage, app } from 'electron'
import { WindowManager } from './window-manager'
import path from 'path'
import { getAppDataDir } from './paths'

export class TrayManager {
  private tray: Tray | null = null
  private windowManager: WindowManager

  constructor(windowManager: WindowManager) {
    this.windowManager = windowManager
  }

  create(): void {
    // Use icon.png as tray icon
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

    // Click tray icon → show window
    this.tray.on('click', () => {
      this.windowManager.show()
    })
  }

  private getIconPath(): string {
    // In production: resources directory
    // In dev: resources folder in electron/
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
```

- [ ] **Step 2: Create updater.ts**

`electron/main/updater.ts`:
```typescript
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

  // Check for updates 1 minute after startup, then every 24 hours
  setTimeout(() => {
    autoUpdater.checkForUpdates().catch(() => {})
  }, 60000)

  setInterval(() => {
    autoUpdater.checkForUpdates().catch(() => {})
  }, 86400000)
}
```

- [ ] **Step 3: Build TypeScript**

```bash
cd /Users/ericlee/workspace/QuantDinger/electron && pnpm run build
```

- [ ] **Step 4: Commit**

```bash
cd /Users/ericlee/workspace/QuantDinger && git add electron/ && git commit -m "feat: add TrayManager and auto-updater for Electron"
```

---

## Task 4: electron-builder Configuration + PyInstaller Spec

**Files:**
- Create: `electron/electron-builder.yml`
- Create: `backend_api_python/axiquant-server.spec` (PyInstaller config)
- Create: `electron/resources/icon.png` (placeholder icon)

- [ ] **Step 1: Create electron-builder.yml**

`electron/electron-builder.yml`:
```yaml
appId: com.axiquant.app
productName: Axi Quant
directories:
  output: dist

mac:
  category: public.app-category.finance
  target:
    - dmg
  icon: resources/icon.icns

win:
  target:
    - nsis
  icon: resources/icon.ico

linux:
  target:
    - AppImage
  icon: resources/icon.png

nsis:
  oneClick: true
  createDesktopShortcut: true
  createStartMenuShortcut: true

files:
  - dist/**/*
  - resources/**/*

extraResources:
  - from: ../backend_dist/axiquant-server
    to: axiquant-server
    filter:
      - "**/*"
```

- [ ] **Step 2: Create PyInstaller spec**

`backend_api_python/axiquant-server.spec`:
```python
# -*- mode: python ; coding: utf-8 -*-
import os
import sys

block_cipher = None

backend_dir = os.path.dirname(os.path.abspath(SPEC))

a = Analysis(
    ['run.py'],
    pathex=[backend_dir],
    binaries=[],
    datas=[
        ('app/services/agent/skills', 'app/services/agent/skills'),
    ],
    hiddenimports=[
        'duckdb', 'httpx', 'akshare', 'yfinance', 'mootdx',
        'flask', 'gunicorn', 'psycopg2', 'httpx',
        'app', 'app.routes', 'app.services', 'app.utils',
        'app.services.agent', 'app.services.agent.tools',
        'app.services.agent.llm', 'app.services.agent.skills',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['matplotlib', 'tkinter', 'PyQt5', 'scipy'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='axiquant-server',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
```

- [ ] **Step 3: Create a placeholder icon**

Create a simple placeholder icon PNG (256x256) for now. Use a simple colored square or download from a free icon source.

```bash
# Create a simple placeholder icon using Python
cd /Users/ericlee/workspace/QuantDinger
python3 -c "
from PIL import Image, ImageDraw
img = Image.new('RGBA', (256, 256), (24, 144, 255, 255))
draw = ImageDraw.Draw(img)
draw.rectangle([40, 40, 216, 216], fill=(255, 255, 255, 255))
draw.text((80, 100), 'AQ', fill=(24, 144, 255), font=None)
img.save('electron/resources/icon.png')
print('Icon created')
" || echo "Pillow not available, creating minimal placeholder"
# If Pillow not available:
python3 -c "
import struct, zlib
def create_png(width, height, color):
    def make_chunk(chunk_type, data):
        chunk = chunk_type + data
        return struct.pack('>I', len(data)) + chunk + struct.pack('>I', zlib.crc32(chunk) & 0xffffffff)
    header = b'\x89PNG\r\n\x1a\n'
    ihdr = make_chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0))
    raw = b''
    for y in range(height):
        raw += b'\x00' + (color * width)
    idat = make_chunk(b'IDAT', zlib.compress(raw))
    iend = make_chunk(b'IEND', b'')
    return header + ihdr + idat + iend
with open('electron/resources/icon.png', 'wb') as f:
    f.write(create_png(256, 256, struct.pack('BBBB', 24, 144, 255, 255)))
print('Placeholder icon created')
"
```

- [ ] **Step 4: Commit**

```bash
cd /Users/ericlee/workspace/QuantDinger && git add electron/ backend_api_python/axiquant-server.spec && git commit -m "feat: add electron-builder config + PyInstaller spec"
```

---

## Task 5: Development Scripts + Launch Integration

**Files:**
- Modify: `electron/package.json` — add dev scripts
- Create: `scripts/electron-dev.sh` — script to run Electron in dev mode

- [ ] **Step 1: Add dev scripts to electron/package.json**

Read current package.json and add:
```json
"scripts": {
  "dev": "tsc && electron .",
  "dev:flask": "cd ../backend_api_python && source .venv/bin/activate && python run.py",
  "dev:frontend": "cd ../AxiQuant-Vue3 && pnpm dev",
  "build": "tsc",
  "pack": "electron-builder --dir",
  "dist": "electron-builder",
  "dist:mac": "electron-builder --mac",
  "dist:win": "electron-builder --win",
  "dist:linux": "electron-builder --linux"
}
```

- [ ] **Step 2: Create scripts/electron-dev.sh**

```bash
#!/bin/bash
# Start Axi Quant in Electron dev mode
# 1. Start Flask backend
# 2. Build and start Electron

set -e
cd "$(dirname "$0")/.."

# Start Flask in background
echo "Starting Flask backend..."
cd backend_api_python
source .venv/bin/activate
python run.py &
FLASK_PID=$!
echo "Flask PID: $FLASK_PID"

# Wait for Flask to be ready
echo "Waiting for Flask to start..."
for i in $(seq 1 30); do
  if curl -s http://localhost:5000/api/health > /dev/null 2>&1; then
    echo "Flask is ready!"
    break
  fi
  sleep 1
done

# Build and start Electron
echo "Starting Electron..."
cd electron
pnpm run build
pnpm run dev

# Cleanup
kill $FLASK_PID 2>/dev/null
echo "Done."
```

- [ ] **Step 3: Commit**

```bash
cd /Users/ericlee/workspace/QuantDinger && git add electron/ scripts/ && git commit -m "feat: add Electron dev scripts and launch integration"
```

---

## Task 6: Final Verification + Cleanup

- [ ] **Step 1: Verify backend tests still pass**

```bash
cd backend_api_python && source .venv/bin/activate && pytest tests/ -v
```

- [ ] **Step 2: Verify Electron TypeScript compiles**

```bash
cd electron && pnpm run build
```

- [ ] **Step 3: Check for any remaining issues**

```bash
grep -rn "QuantDinger\|quantdinger" electron/ || echo "Clean"
```

- [ ] **Step 4: Update CLAUDE.md to mention Electron**

Add a section for Electron development commands.

- [ ] **Step 5: Commit final cleanup**

```bash
cd /Users/ericlee/workspace/QuantDinger && git add -A && git commit -m "chore: Phase 5 final verification and cleanup"
```