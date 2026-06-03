# Axi Quant 调试启动与打包手册

## 目录

1. [环境准备](#1-环境准备)
2. [后端调试启动](#2-后端调试启动)
3. [前端调试启动](#3-前端调试启动)
4. [前后端联调](#4-前后端联调)
5. [Docker 调试启动](#5-docker-调试启动)
6. [Electron 桌面端调试](#6-electron-桌面端调试)
7. [MCP Server 调试](#7-mcp-server-调试)
8. [后端打包](#8-后端打包)
9. [前端打包](#9-前端打包)
10. [Electron 桌面端打包](#10-electron-桌面端打包)
11. [测试](#11-测试)
12. [常见问题排查](#12-常见问题排查)

---

## 1. 环境准备

### 必要工具

| 工具 | 最低版本 | 安装方式 |
|------|---------|---------|
| Python | 3.12 | 系统包管理器或 pyenv |
| Node.js | 18+ | 系统包管理器或 nvm |
| pnpm | 8+ | `npm install -g pnpm` |
| Docker | 20+ | Docker Desktop |
| uv | 最新 | `pip install uv` 或 `brew install uv` |

### 配置文件

```bash
# 后端配置（必须）
cd backend_api_python
cp env.example .env
# 编辑 .env，重点设置：
#   SECRET_KEY=<随机值，生产环境必须修改>
#   ADMIN_USER / ADMIN_PASSWORD
#   LLM_PROVIDER 和对应 API Key
#   PROXY_URL（如在中国大陆需要访问海外交易所 API）

# 生成安全 SECRET_KEY
python3 -c "import secrets; print(secrets.token_hex(32))"
# 或使用项目脚本
bash scripts/generate-secret-key.sh
```

### 数据库

本项目使用 **DuckDB**（嵌入式单文件数据库），本地开发无需启动数据库服务。数据文件自动创建于：

- macOS: `~/Library/Application Support/AxiQuant/axiquant.duckdb`
- Linux: `~/.local/share/AxiQuant/axiquant.duckdb`
- Windows: `%APPDATA%\AxiQuant\axiquant.duckdb`

可通过 `.env` 中 `AXIQUANT_DATA_DIR` 覆盖路径。Docker 部署使用 PostgreSQL。

---

## 2. 后端调试启动

### 本地开发模式（推荐调试方式）

```bash
cd backend_api_python

# 创建虚拟环境
uv venv .venv
source .venv/bin/activate

# 安装依赖
uv pip install -r requirements.txt

# 确保 .env 已配置
cp env.example .env  # 首次运行

# 启动 Flask 开发服务器（自动重载）
python run.py
```

默认监听 `http://0.0.0.0:5000`，开启 Flask debug 模式（代码修改自动重载）。

### 关键环境变量调试

```bash
# 开启 debug 模式 + 详细日志
PYTHON_API_DEBUG=true python run.py

# 更改端口
PYTHON_API_PORT=5001 python run.py

# 自定义数据目录
AXIQUANT_DATA_DIR=/tmp/axiquant-debug python run.py
```

### Gunicorn 生产模式（本地模拟）

```bash
cd backend_api_python
source .venv/bin/activate

# 单 worker + 8 线程（默认）
gunicorn -c gunicorn_config.py "run:app"

# 多 worker（压测用）
GUNICORN_WORKERS=4 GUNICORN_THREADS=8 gunicorn -c gunicorn_config.py "run:app"
```

### 调试技巧

- **热重载**：`PYTHON_API_DEBUG=true` 时 Flask 自动检测文件变化并重载
- **请求日志**：`.env` 中 `ENABLE_REQUEST_LOG=true` 开启详细请求日志
- **健康检查**：`curl http://localhost:5000/api/health`
- **后台服务开关**：
  - `ENABLE_PENDING_ORDER_WORKER=true/false` — 待执行订单轮询
  - `ENABLE_PORTFOLIO_MONITOR=true/false` — 仓位监控
  - `DISABLE_RESTORE_RUNNING_STRATEGIES=true` — 跳过启动时恢复运行中的策略

---

## 3. 前端调试启动

### Vite 开发服务器

```bash
cd AxiQuant-Vue3

# 安装依赖
pnpm install

# 启动开发服务器（HMR 热模块替换）
pnpm dev
```

默认监听 `http://localhost:8889`，Vite 配置了 `/api` 请求自动代理到 `http://localhost:5000`。

### 调试配置

Vite 配置（`vite.config.ts`）中的关键选项：

```typescript
server: {
  port: 8889,
  proxy: {
    '/api': {
      target: 'http://localhost:5000',  // 后端地址
      changeOrigin: true,
    },
  },
}
```

修改 `target` 可指向不同的后端实例（如 Docker 中的 `http://localhost:5000`）。

### TypeScript 类型检查

```bash
cd AxiQuant-Vue3
pnpm run type-check  # 如果有此脚本
# 或直接
npx vue-tsc --noEmit
```

### ESLint

```bash
cd AxiQuant-Vue3
pnpm lint
```

---

## 4. 前后端联调

### 推荐流程

1. 启动后端：`cd backend_api_python && source .venv/bin/activate && python run.py`
2. 启动前端：`cd AxiQuant-Vue3 && pnpm dev`
3. 打开浏览器访问 `http://localhost:8889`
4. 前端 `/api` 请求通过 Vite proxy 自动转发到后端

### 端口映射

| 服务 | 端口 | 说明 |
|------|------|------|
| 后端 Flask | 5000 | REST API |
| 前端 Vite | 8889 | 开发模式（代理到 5000） |
| 前端 nginx | 8888 | Docker 生产模式 |

### 登录信息

默认管理员账号（来自 `.env`）：
- 用户名: `axiquant`
- 密码: `123456`

---

## 5. Docker 调试启动

### 一键启动全栈

```bash
# 本地构建后端 + 拉取前端镜像
docker compose up -d --build

# 仅重建后端
docker compose up -d --build backend

# 查看日志
docker compose logs -f backend
docker compose logs -f frontend
```

### 全部本地构建（含前端源码）

```bash
# 确保 AxiQuant-Vue3 目录存在
docker compose up -d --build
```

Compose 会检测 `./AxiQuant-Vue3/` 目录，若存在则从源码构建前端镜像。

### GHCR 预构建镜像（零源码部署）

```bash
curl -O https://raw.githubusercontent.com/brokermr810/AxiQuant/main/docker-compose.ghcr.yml
curl -o backend.env https://raw.githubusercontent.com/brokermr810/AxiQuant/main/backend_api_python/env.example

# 编辑 backend.env 设置 SECRET_KEY
docker compose -f docker-compose.ghcr.yml up -d
```

### Docker 调试技巧

```bash
# 进入后端容器执行命令
docker compose exec backend bash

# 实时查看后端日志
docker compose logs -f --tail=100 backend

# 查看数据库状态
docker compose exec postgres pg_isready -U axiquant

# 连接 PostgreSQL
docker compose exec postgres psql -U axiquant -d axiquant

# 重启单个服务（保留数据）
docker compose restart backend

# 强制重建（清除缓存）
docker compose build --no-cache backend
```

### Docker 网络与端口

容器间通过 `axiquant-network` 互通：
- backend → postgres: `postgres:5432`
- backend → redis: `redis:6379`
- frontend → backend: `backend:5000`

宿主机暴露：
- `127.0.0.1:5000` → backend API
- `127.0.0.1:8888` → frontend nginx
- `127.0.0.1:5432` → PostgreSQL（仅调试用）
- `127.0.0.1:6379` → Redis（仅调试用）

### 环境变量覆盖（项目根 `.env`）

```bash
# 创建项目根 .env 控制 Docker Compose 变量
IMAGE_PREFIX=docker.m.daocloud.io/library/  # 国内镜像加速
IMAGE_TAG=v3.0.10                            # 固定版本
FRONTEND_TAG=latest                          # 前端版本独立控制
BUILD_REGION=cn                              # 构建时使用国内镜像源
BACKEND_PORT=0.0.0.0:5000:5000              # 暴露到所有网卡
```

---

## 6. Electron 桌面端调试

### 开发模式（Flask + Electron）

```bash
# 一键脚本（自动启动 Flask + Electron）
./scripts/electron-dev.sh
```

脚本流程：
1. 启动 Flask 后端（后台进程）
2. 等待 `/api/health` 就绪（最多 30 秒）
3. 编译 Electron TypeScript + 启动 Electron 窗口
4. 退出时自动 kill Flask 进程

### 手动分步启动

```bash
# Step 1: 启动后端
cd backend_api_python && source .venv/bin/activate && python run.py &

# Step 2: 编译并启动 Electron
cd electron
pnpm install
pnpm run build    # TypeScript 编译
npx electron .    # 启动 Electron 窗口
```

### Electron 架构

- **打包模式**：Electron 启动嵌入的 `axiquant-server` 二进制（PyInstaller 产物），数据存储在用户 AppData 目录
- **开发模式**：Electron 启动本地 `python -m app`，使用开发服务器
- FlaskManager 通过 `/api/health` 健康检查确认后端就绪（最多 60 次轮询，间隔 500ms）
- 关闭窗口不退出应用（继续在系统托盘运行）

### 调试 Electron 主进程

```bash
cd electron
# 启动时开启 DevTools
npx electron . --devtools
```

在 Electron 窗口中按 `Cmd+Option+I`（macOS）或 `Ctrl+Shift+I`（Windows）打开 DevTools。

---

## 7. MCP Server 调试

```bash
cd mcp_server

# 安装（开发模式）
pip install -e ".[dev]"

# 启动 stdio MCP 服务器
axiquant-mcp
```

MCP Server 是轻量代理层，通过 httpx 调用后端 REST API。需要后端已运行在 `http://localhost:5000`。

---

## 8. 后端打包

### Docker 镜像

```bash
# 构建（默认 cn 镜像源）
docker compose build backend

# 海外构建（使用官方源）
BUILD_REGION=global docker compose build backend
```

Dockerfile 关键点：
- 基于 `python:3.12-slim-bookworm`
- `BUILD_REGION=cn` 时自动使用阿里云 apt/PyPI 镜像，失败回退官方源
- 入口脚本自动检测 SECRET_KEY，使用默认值时自动生成随机密钥
- 运行命令: `gunicorn -c gunicorn_config.py "run:app"`

### PyInstaller 单文件打包

```bash
# 一键脚本
./scripts/build-server.sh

# 手动执行
cd backend_api_python
source .venv/bin/activate
uv pip install pyinstaller
pyinstaller axiquant-server.spec --clean --noconfirm
```

产出位置：
- 单文件模式: `backend_api_python/dist/axiquant-server`
- 自动复制到: `backend_dist/axiquant-server`

产物供 Electron 打包时嵌入（见 `electron-builder.yml` 的 `extraResources`）。

**注意事项**：
- spec 文件已列出所有 hiddenimports，新增路由/服务模块时需同步更新 `axiquant-server.spec`
- 排除了 matplotlib、tkinter 等大型未使用库
- akshare 的 `file_fold/calendar.json` 通过 datas 显式打包

---

## 9. 前端打包

### 生产构建

```bash
cd AxiQuant-Vue3
pnpm build
```

产出在 `AxiQuant-Vue3/dist/`，静态文件可直接由 nginx 托管。

### Docker 镜像打包

```bash
# 从本地源码构建前端镜像
docker compose build frontend

# 查看产出镜像
docker images | grep axiquant-frontend
```

前端 Docker 镜像内含 nginx，将 `BACKEND_URL` 环境变量注入 nginx 配置中的 `proxy_pass`。

### 版本标签

镜像标签优先级（高到低）：
1. `FRONTEND_TAG` — 前端独立版本
2. `IMAGE_TAG` — 统一版本（前后端共用）
3. `latest` — 默认

---

## 10. Electron 桌面端打包

### macOS DMG

```bash
# 一键脚本（含后端打包 + 图标生成 + Electron 构建）
./scripts/build-electron.sh

# 手动构建
cd electron
pnpm install
pnpm run build          # TypeScript 编译
CSC_IDENTITY_AUTO_DISCOVERY=false pnpm run dist:mac
```

产出位置: `electron/dist/*.dmg`

### Windows NSIS 安装包

```bash
cd electron
pnpm install
pnpm run build
pnpm run dist:win
```

产出位置: `electron/dist/*.exe`

### Linux AppImage

```bash
cd electron
pnpm install
pnpm run build
pnpm run dist:linux
```

### 打包前提

1. **后端二进制必须存在**: `backend_dist/axiquant-server`（由 `scripts/build-server.sh` 生成）
2. `electron-builder.yml` 将 `axiquant-server` 打入 `extraResources`
3. macOS 图标: `electron/resources/icon.icns`（脚本自动从 `icon.png` 生成）
4. Windows 图标: `electron/resources/icon.ico`

### electron-builder 配置

| 配置项 | 值 |
|--------|-----|
| appId | `com.axiquant.app` |
| productName | `Axi Quant` |
| macOS target | DMG |
| Windows target | NSIS (一键安装) |
| Linux target | AppImage |
| 内嵌资源 | `backend_dist/axiquant-server` → `extraResources` |

---

## 11. 测试

### 后端测试（pytest）

```bash
cd backend_api_python
source .venv/bin/activate

# 全量测试
pytest tests/ -v

# 单文件
pytest tests/test_strategy_lifecycle.py -v

# 按名称模式
pytest tests/ -k "test_health" -v

# 按标记分类
pytest tests/ -m unit -v        # 单元测试
pytest tests/ -m integration -v # 集成测试

# 覆盖率
pytest tests/ --cov=app --cov-report=term-missing
```

测试配置（`pytest.ini`）：
- `testpaths = tests`
- markers: `unit`, `integration`
- 默认 `-v --tb=short`

集成测试使用 DuckDB 真实数据库（嵌入式，无需外部服务）。

### 前端测试（vitest）

```bash
cd AxiQuant-Vue3

# 运行测试
pnpm test

# 监听模式
pnpm test:watch
```

vitest 配置（`vitest.config.ts`）：
- 环境: `happy-dom`
- 全局 API: `globals: true`

---

## 12. 常见问题排查

### SECRET_KEY 报错

容器拒绝启动或日志显示安全警告：

```bash
# 生成新密钥并写入 .env
python3 -c "import secrets; print(secrets.token_hex(32))"
# 将输出写入 backend_api_python/.env 的 SECRET_KEY= 行
```

Docker 入口脚本会自动处理默认 SECRET_KEY，但建议手动设置持久密钥。

### 端口冲突

```bash
# 检查端口占用
lsof -i :5000  # 后端
lsof -i :8889  # 前端开发
lsof -i :8888  # 前端生产/Docker

# 修改端口
PYTHON_API_PORT=5001 python run.py     # 后端
# 前端在 vite.config.ts 的 server.port 修改
```

### 代理问题（中国大陆）

后端 `run.py` 自动设置 `HTTP_PROXY`/`HTTPS_PROXY` 并绕过国内金融数据源：

```bash
# 在 .env 中设置代理
PROXY_URL=http://127.0.0.1:7890
# 或 SOCKS5
PROXY_URL=socks5h://127.0.0.1:10808
```

国内域名（eastmoney、sina 等）自动加入 `NO_PROXY`，不走代理。

### Docker 构建超时

```bash
# 使用国内镜像加速
IMAGE_PREFIX=docker.m.daocloud.io/library/ docker compose build

# 或在 Docker Desktop 设置中添加 registry-mirrors
# 海外构建
BUILD_REGION=global docker compose build backend
```

### PyInstaller 打包遗漏模块

如果运行打包产物时报 `ModuleNotFoundError`：

1. 在 `backend_api_python/axiquant-server.spec` 的 `hiddenimports` 列表中添加缺失模块
2. 如有数据文件遗漏，在 `datas` 列表中添加
3. 重新 `pyinstaller axiquant-server.spec --clean --noconfirm`

### Electron 打包后 Flask 无法启动

检查：
1. `backend_dist/axiquant-server` 是否存在且可执行
2. `AXIQUANT_DATA_DIR` 是否可写
3. Electron 日志中 `[Flask]` 前缀的输出
4. 系统托盘图标是否出现（窗口可能隐藏）

### 数据库迁移

```bash
# 本地 DuckDB：应用启动时自动执行 migrations/init.sql
# Docker PostgreSQL：init.sql 挂载为 entrypoint-initdb.d，首次启动自动执行

# 手动触发迁移（本地）
cd backend_api_python
source .venv/bin/activate
python -c "from app.utils.db_duckdb import get_db; db = get_db(); db.execute_sql_file('migrations/init.sql')"
```

### Redis 连接问题

本地开发不依赖 Redis（缓存功能可选）。Docker 模式需要 Redis：

```bash
# 检查 Redis 连通
docker compose exec redis redis-cli ping
# 应返回 PONG
```

---

## 快速参考卡

| 场景 | 命令 |
|------|------|
| 本地后端调试 | `cd backend_api_python && source .venv/bin/activate && python run.py` |
| 本地前端调试 | `cd AxiQuant-Vue3 && pnpm dev` |
| Docker 全栈启动 | `docker compose up -d --build` |
| Electron 开发模式 | `./scripts/electron-dev.sh` |
| 后端 PyInstaller 打包 | `./scripts/build-server.sh` |
| Electron macOS 打包 | `./scripts/build-electron.sh` |
| 后端测试 | `pytest tests/ -v` |
| 前端测试 | `cd AxiQuant-Vue3 && pnpm test` |
| 查看后端日志 | `docker compose logs -f backend` |
| 健康检查 | `curl http://localhost:5000/api/health` |