# Axi Quant — Electron 桌面 APP 封装设计

> 桌面应用壳，一键安装即用
> 主文档：[总体设计](2026-05-23-axiquant-reform-main.md)

## 1. Electron 角色

Electron 仅负责窗口管理和系统托盘，不承载任何业务逻辑。所有业务逻辑在 Flask 后端内。

```
Electron main 进程职责：
  • 创建 BrowserWindow
  • 启动 Flask 子进程（后端）
  • 系统托盘（最小化到托盘运行）
  • 自动更新（electron-updater）
  • 窗口生命周期管理
```

## 2. 项目结构

```
electron/
├── main/
│   ├── main.ts            # Electron main 进程入口
│   ├── flask-manager.ts   # Flask 子进程管理
│   ├── tray-manager.ts    # 系统托盘管理
│   └── updater.ts         # 自动更新管理
│   ├── window-manager.ts  # BrowserWindow 管理
│   └── paths.ts           # 数据目录路径管理
│
├── preload/
│   ├── preload.ts         # preload 脚本（IPC 桥接）
│
├── resources/
│   ├── icon.icns          # macOS 图标
│   ├── icon.ico           # Windows 图标
│   ├── icon.png           # Linux 图标
│
├── electron-builder.yml   # electron-builder 配置
├── tsconfig.json          # TypeScript 配置
└
├── package.json           # Electron 依赖
```

## 3. 启动流程

```
用户点击 APP 图标
  → Electron main 进程启动
  → paths.ts 初始化数据目录（~/Library/Application Support/AxiQuant/）
  → flask-manager.ts spawn Flask 子进程
    → Flask 初始化 DuckDB（首次启动创建数据库和表）
    → Flask 初始化 Agent 模块
    → Flask 启动 HTTP 服务（localhost:5000）
  → window-manager.ts 创建 BrowserWindow
  → flask-manager.ts 轮询 /healthz 等待 Flask 就绪
  → BrowserWindow 加载 http://localhost:5000
  → 用户看到 Agent 对话首页
```

## 4. Flask 子进程管理

### 4.1 flask-manager.ts

```typescript
class FlaskManager {
  private flaskProcess: ChildProcess | null = null
  private port: number = 5000
  private healthCheckInterval: number = 500  // ms
  private maxHealthChecks: number = 60       // 30s timeout

  async start(): Promise<void> {
    // 确定数据目录
    const dataDir = getAppDataDir()
    // 确保 Python 环境可用
    const pythonPath = await this.findPython()

    this.flaskProcess = spawn(pythonPath, [
      '-m', 'app',  // Flask app 入口
      '--port', this.port.toString(),
      '--data-dir', dataDir,
    ], {
      env: { ...process.env, AXIQUANT_DATA_DIR: dataDir },
      stdio: ['pipe', 'pipe', 'pipe']
    })

    // 等待 Flask 就绪
    await this.waitForHealth()
  }

  async waitForHealth(): Promise<void> {
    for (let i = 0; i < this.maxHealthChecks; i++) {
      try {
        const response = await fetch(`http://localhost:${this.port}/healthz`)
        if (response.ok) return
      } catch {}
      await new Promise(resolve => setTimeout(resolve, this.healthCheckInterval))
    }
    throw new Error('Flask failed to start within timeout')
  }

  stop(): void {
    if (this.flaskProcess) {
      this.flaskProcess.kill('SIGTERM')
      this.flaskProcess = null
    }
  }
}
```

### 4.2 Python 打包方式

Flask 后端需要与 Electron 安装包一起分发。两种方案：

| 方案 | 说明 | 推荐 |
|------|------|------|
| **嵌入 Python 解释器** | 使用 PyInstaller 将 Flask 打包为独立可执行文件，与 Electron 安装包一起分发 | 推荐 |
| **系统 Python** | 要求用户本地安装 Python，Electron spawn 系统 Python | 不推荐（用户需额外安装） |

推荐使用 PyInstaller 将 Flask + DuckDB + Agent 模块打包为单一可执行文件（`axiquant-server`），嵌入 Electron 安装包。

### 4.3 PyInstaller 配置

```python
# axiquant-server.spec
a = Analysis(
    ['app/main.py'],
    pathex=['backend_api_python'],
    binaries=[],
    datas=[
        ('app/services/agent/skills', 'app/services/agent/skills'),  # Agent 技能 markdown
        ('app/migrations', 'app/migrations'),  # 初始化 SQL
    ],
    hiddenimports=['duckdb', 'httpx', 'akshare', 'yfinance', 'mootdx'],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, name='axiquant-server')
```

## 5. 系统托盘

### 5.1 tray-manager.ts

```typescript
class TrayManager {
  private tray: Tray | null = null

  create(): void {
    const icon = nativeImage.createFromPath(getIconPath())
    this.tray = new Tray(icon)

    this.tray.setToolTip('Axi Quant')

    const contextMenu = Menu.buildFromTemplate([
      { label: '打开 Axi Quant', click: () => this.showWindow() },
      { label: '策略状态', click: () => this.showStrategyStatus() },
      { type: 'separator' },
      { label: '退出', click: () => app.quit() }
    ])

    this.tray.setContextMenu(contextMenu)
  }

  showStrategyStatus(): void {
    // 调用 Flask API 查询活跃模拟策略状态
    fetch('http://localhost:5000/api/sim-strategy/active-status')
      .then(r => r.json())
      .then(data => {
        // 在托盘菜单或小窗口中展示策略运行状态
      })
  }
}
```

### 5.2 最小化行为

- 用户关闭窗口 → 最小化到系统托盘（不退出）
- 有活跃模拟策略时 → 保持运行，托盘图标显示策略数
- 无活跃策略时 → 仍保持运行，等待用户操作
- 用户通过托盘菜单"退出" → 真正退出（先停止所有策略守护线程）

## 6. 数据目录

### 6.1 paths.ts

```typescript
import { app } from 'electron'
import path from 'path'

export function getAppDataDir(): string {
  // macOS: ~/Library/Application Support/AxiQuant/
  // Windows: %APPDATA%/AxiQuant/
  // Linux: ~/.local/share/AxiQuant/
  return app.getPath('userData')
}

export function getDBPath(): string {
  return path.join(getAppDataDir(), 'axiquant.duckdb')
}

export function getMemoryDBPath(): string {
  return path.join(getAppDataDir(), 'axiquant_memory.db')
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
```

### 6.2 首次启动初始化

APP 首次启动时，Electron main 进程确保数据目录存在：

```typescript
import fs from 'fs'

function ensureDataDirs(): void {
  const dirs = [getAppDataDir(), getLogsDir(), getExportsDir(), getUploadsDir()]
  for (const dir of dirs) {
    if (!fs.existsSync(dir)) {
      fs.mkdirSync(dir, { recursive: true })
    }
  }
}
```

Flask 子进程启动时，通过 `AXIQUANT_DATA_DIR` 环境变量知道数据目录位置，首次启动自动创建 DuckDB 数据库和所有表。

## 7. 自动更新

### 7.1 electron-updater 配置

```typescript
import { autoUpdater } from 'electron-updater'

export function setupAutoUpdater(): void {
  autoUpdater.autoDownload = false
  autoUpdater.autoInstallOnAppQuit = true

  autoUpdater.on('update-available', (info) => {
    // 通知用户有新版本
    dialog.showMessageBox({
      type: 'info',
      title: '发现新版本',
      message: `Axi Quant ${info.version} 可用，是否立即更新？`,
      buttons: ['更新', '稍后']
    }).then(({ response }) => {
      if (response === 0) {
        autoUpdater.downloadUpdate()
      }
    })
  })

  autoUpdater.on('update-downloaded', () => {
    autoUpdater.quitAndInstall()
  })

  // 检查更新（启动后1分钟，之后每24小时）
  setTimeout(() => autoUpdater.checkForUpdates(), 60000)
  setInterval(() => autoUpdater.checkForUpdates(), 86400000)
}
```

### 7.2 更新源

从 GitHub Releases 或自建 CDN 获取更新。更新包含：
- Electron 壳（前端资源 + main 进程）
- axiquant-server（Flask 后端可执行文件）

### 7.3 更新包结构

```
Axi-Quant-mac-x64.dmg (macOS)
  ├── Electron APP 壳
  ├── axiquant-server（Flask 后端）
  ├── 内嵌 Node.js 运行时
  └── 内嵌 Python 运行时（PyInstaller 打包）
```

## 8. 安装包配置

### 8.1 electron-builder.yml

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

extraResources:
  - from: backend_dist/axiquant-server
    to: axiquant-server
```

### 8.2 安装包格式

| 平台 | 格式 | 说明 |
|------|------|------|
| macOS | Axi-Quant.dmg | 拖拽安装 |
| Windows | Axi-Quant.exe | NSIS 一键安装 |
| Linux | Axi-Quant.AppImage | 无需安装，直接运行 |

## 9. 开发模式

开发时不需要 Electron，直接本地调试：

```bash
# 后端
cd backend_api_python
python run.py  --data-dir ~/.local/share/AxiQuant  --port 5000

# 前端
cd AxiQuant-Vue
pnpm serve  # dev server，proxy 到 localhost:5000
```

Electron 只在打包发布时介入。开发阶段纯 Web 开发流程。

## 10. 打包发布流程

```
1. PyInstaller 打包 Flask 后端
   cd backend_api_python
   pyinstaller axiquant-server.spec
   → 生成 backend_dist/axiquant-server

2. 构建前端
   cd AxiQuant-Vue
   pnpm build
   → 生成 dist/ 目录

3. 将前端 dist/ 复制到 Flask static 目录
   cp AxiQuant-Vue/dist/* backend_api_python/app/static/

4. electron-builder 打包
   cd electron
   electron-builder --mac
   → 生成 dist/Axi-Quant.dmg

5. 发布到 GitHub Releases 或自建 CDN
```