# Axi Quant — 品牌重命名设计

> Axi Quant → Axi Quant 全量标识替换
> 主文档：[总体设计](2026-05-23-axiquant-reform-main.md)

## 1. 重命名范围

所有 Axi Quant 相关标识统一替换为 Axi Quant / axiquant。

## 2. 标识替换清单

### 2.1 项目/品牌名称

| 原标识 | 新标识 | 说明 |
|--------|--------|------|
| Axi Quant | Axi Quant | 项目名称/品牌名 |
| AxiQuant-Vue | AxiQuant-Vue | 前端子目录名 |
| axiquant | axiquant | Python 包名/模块名 |
| axiquant-mcp | axiquant-mcp | MCP 服务 CLI 命令名 |
| Axi Quant API | Axi Quant API | 后端 API 品牌名 |

### 2.2 数据库/文件名

| 原标识 | 新标识 | 说明 |
|--------|--------|------|
| axiquant.duckdb | axiquant.duckdb | 主数据库文件名 |
| axiquant_memory.db | axiquant_memory.db | Agent 会话记忆文件名 |
| ~/.axiquant/ | ~/Library/Application Support/AxiQuant/（macOS） | 数据目录 |
| (同上) | %APPDATA%/AxiQuant/（Windows） | 数据目录 |
| (同上) | ~/.local/share/AxiQuant/（Linux） | 数据目录 |

### 2.3 环境变量

| 原标识 | 新标识 | 说明 |
|--------|--------|------|
| AXIQUANT_DATA_DIR | AXIQUANT_DATA_DIR | 数据目录环境变量 |
| AXIQUANT_SECRET_KEY | AXIQUANT_SECRET_KEY | 密钥环境变量 |
| AXIQUANT_* | AXIQUANT_* | 所有项目特定环境变量 |

### 2.4 配置文件

| 原标识 | 新标识 | 说明 |
|--------|--------|------|
| docker-compose.yml (Axi Quant引用) | docker-compose.yml (AxiQuant引用) | Docker 配置 |
| env.example | env.example | 更新内部注释和变量名 |
| .env | .env | 更新内部变量名 |
| pyproject.toml | pyproject.toml | 更新包名、CLI 入口名 |

### 2.5 Python 代码标识

| 原标识 | 新标识 | 说明 |
|--------|--------|------|
| `import axiquant` | `import axiquant` | Python 包导入 |
| `from axiquant.xxx` | `from axiquant.xxx` | Python 子包导入 |
| `axiquant-mcp` CLI 命令 | `axiquant-mcp` CLI 命令 | MCP 服务器 CLI |
| `axiquant` CLI 命令 | `axiquant` CLI 命令 | 主 CLI |
| db 表前缀 `qd_` | 保留 `qd_` | 表前缀保持不变（`qd_` 已是缩写，改 `aq_` 会增加混淆） |

### 2.6 前端代码标识

| 原标识 | 新标识 | 说明 |
|--------|--------|------|
| Vue 项目名 `axiquant-vue` | `axiquant-vue` | package.json name |
| localStorage key `qd_*` | 保留 `qd_*` | 浏览器存储 key 保持 |
| API 路径 `/api/qd/*` | 保留 `/api/*` | API 路径简化 |
| window title `Axi Quant` | `Axi Quant` | 窗口标题 |
| loading 页品牌名 | Axi Quant | 加载页文本 |
| logo/图标资源 | Axi Quant 品牌 | logo 图片替换 |

### 2.7 UI 文本

| 原文本 | 新文本 | 出现位置 |
|--------|--------|---------|
| Axi Quant | Axi Quant | 所有页面标题、导航栏、footer |
| Axi Quant 量化交易平台 | Axi Quant AI 交易助手 | 首页/关于页 |
| 关于 Axi Quant | 关于 Axi Quant | 关于页 |

### 2.8 国际化文件

所有 8 种语言的 i18n 文件中，将品牌名从 Axi Quant 替换为 Axi Quant。

### 2.9 安装包

| 原标识 | 新标识 | 说明 |
|--------|--------|------|
| Axi Quant.dmg | Axi-Quant.dmg | macOS 安装包 |
| Axi Quant.exe | Axi-Quant.exe | Windows 安装包 |
| Axi Quant.AppImage | Axi-Quant.AppImage | Linux 安装包 |
| appId: com.axiquant.app | appId: com.axiquant.app | Electron appId |

### 2.10 Docker 镜像

| 原标识 | 新标识 | 说明 |
|--------|--------|------|
| axiquant/backend | axiquant/backend | Docker 镜像名 |
| axiquant/frontend | axiquant/frontend | Docker 镜像名 |
| ghcr.io/xxx/axiquant | ghcr.io/xxx/axiquant | GHCR 镜像路径 |

### 2.11 Git/仓库

| 原标识 | 新标识 | 说明 |
|--------|--------|------|
| 仓库名 Axi Quant | AxiQuant（建议重命名 GitHub 仓库） | Git 仓库 |
| Docker Hub 组织 | 对应调整 | Docker 组织 |

## 3. 替换执行策略

### 3.1 优先级

1. **P0（立即替换）**：用户可见的品牌名（UI文本、窗口标题、安装包名、logo）
2. **P1（功能开发前替换）**：Python包名、环境变量、配置文件、数据库文件名
3. **P2（可选替换）**：Docker镜像名、GHCR路径、localStorage key

### 3.2 表前缀决策

数据库表前缀 `qd_` 保持不变。理由：
- 改为 `aq_` 会增加认知混淆（`qd_` 已是团队熟悉的缩写）
- 表前缀是内部标识，用户不可见
- 大量 SQL 代码和 DuckDB 查询需要修改，成本高收益低

### 3.3 API 路径简化

原 Axi Quant API 路径可能包含 `qd` 前缀。改造后简化为纯语义路径：

```
原：/api/qd/strategy/list
新：/api/strategy/list
```

移除品牌前缀，路径直接表达功能语义。

## 4. Logo/品牌资源

### 4.1 需要新增的品牌资源

| 资源 | 用途 | 格式 |
|------|------|------|
| logo.svg | 网页 logo、loading 页 | SVG |
| logo-256.png | 系统托盘图标 | PNG 256x256 |
| icon.icns | macOS APP 图标 | ICNS |
| icon.ico | Windows APP 图标 | ICO |
| icon.png | Linux APP 图标 | PNG 512x512 |
| banner.png | 安装包背景 | PNG |

### 4.2 品牌风格

Axi Quant 品牌：简洁、专业、金融科技感。配色和字体待设计（可在后续开发中迭代）。

## 5. 文档和注释

### 5.1 代码注释中的品牌名

代码注释中出现的 "Axi Quant" 替换为 "Axi Quant"。但根据编码规范，应减少注释数量，只保留必要的 WHY 注释。因此注释替换优先级低。

### 5.2 README/文档

项目 README 和开发文档中的品牌名需替换。

### 5.3 CLAUDE.md

`CLAUDE.md` 中所有 Axi Quant 引用替换为 Axi Quant。包括项目描述、命令示例、架构说明等。