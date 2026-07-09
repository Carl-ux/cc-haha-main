# 中文操作手册

这份手册面向第一次接手 Claude Code Haha 的使用者和维护者。它先解释工程文件各自负责什么，再给出从安装、配置、启动、日常使用到验证排障的完整操作流程。

如果你只想快速跑起来，先看“推荐操作路径”。如果你要二次开发或排查问题，再看“工程文件解读”和“本地验证”。

## 一、工程文件解读

Claude Code Haha 是一个 Bun + TypeScript 的 Coding Agent 工程，包含 CLI、本地服务、Electron 桌面端、IM 适配器、文档站和发布质量门禁。

```mermaid
flowchart LR
    U["用户"] --> D["桌面端 Electron / Web UI"]
    U --> C["CLI: bin/claude-haha"]
    U --> I["IM: Telegram / 飞书 / 微信 / 钉钉 / WhatsApp"]
    D --> S["本地 Server: src/server"]
    I --> A["adapters/*"]
    A --> S
    C --> R["Agent Runtime: src"]
    S --> R
    R --> P["模型提供商 / Anthropic 兼容 API"]
    R --> T["工具系统 / MCP / Skills / Computer Use"]
```

| 路径 | 作用 | 操作重点 |
|------|------|----------|
| `bin/claude-haha` | CLI 启动脚本 | 自动加载 `.env`，保留启动时的工作目录到 `CALLER_DIR` |
| `src/entrypoints/cli.tsx` | CLI 启动入口 | 处理快速路径、特殊子命令、降级入口和主 CLI 加载 |
| `src/main.tsx` | TUI 和 Commander 主逻辑 | 定义交互模式、`-p` 无头模式、模型、权限、MCP、插件、服务端等参数 |
| `src/server/` | 本地 API / WebSocket 服务 | 桌面端、H5、IM 适配器都通过它创建和连接会话 |
| `src/tools/` | Agent 工具 | 包含 Bash、Read、Edit、Write、Grep、MCP 等工具能力 |
| `src/commands/` | 斜杠命令 | 提供 `/commit`、`/review`、`/memory`、`/help` 等命令 |
| `src/services/` | 服务层 | API、MCP、OAuth、provider、记忆、插件、LSP、统计等能力 |
| `desktop/` | Electron + React 桌面端 | 图形化工作台、Provider 设置、会话、Diff、H5、IM、定时任务 |
| `adapters/` | IM 适配器 | Telegram、飞书、微信、钉钉、WhatsApp 的 sidecar 运行时代码 |
| `docs/` | VitePress 文档站 | 中文文档在根目录，英文文档在 `docs/en/` |
| `scripts/quality-gate/` | 质量门禁 | PR、coverage、desktop smoke、provider smoke、release gate |
| `.env.example` | 环境变量模板 | 给 MiniMax、OpenAI/LiteLLM、DeepSeek/LiteLLM、OpenRouter 留了配置样例 |
| `package.json` | 根工程脚本 | CLI、服务端、文档、质量门禁和检查入口 |
| `desktop/package.json` | 桌面端脚本 | Vite dev/build、Electron build/package、桌面端测试 |
| `adapters/package.json` | IM 脚本 | 各 IM 平台 adapter 的启动和测试命令 |

## 二、推荐操作路径

### 普通用户

1. 优先下载桌面端安装包。
2. 在桌面端 Settings 里配置 Provider、API Key 和默认模型。
3. 新建会话，选择项目目录，开始对话。
4. 需要远程访问时再开启 H5 或 IM 接入。

### 源码使用者

1. 安装 Bun。
2. 在根目录运行 `bun install`。
3. 复制 `.env.example` 为 `.env`，填入模型提供商配置。
4. 运行 `./bin/claude-haha` 使用 CLI，或启动 server + desktop dev 使用 Web UI。

### 维护者

1. 先用 `bun run check:impact` 判断改动面。
2. 小改动跑对应窄测试。
3. PR-ready 前运行 `bun run verify`。
4. 桌面、native、release、provider/runtime 等高风险改动按质量门禁补充验证。

## 三、安装与初始化

### 安装桌面端

前往 GitHub Releases 下载对应平台安装包：

| 平台 | 文件 |
|------|------|
| macOS Apple Silicon | `Claude-Code-Haha-<版本>-mac-arm64.dmg` |
| macOS Intel | `Claude-Code-Haha-<版本>-mac-x64.dmg` |
| Windows x64 | `Claude-Code-Haha-<版本>-win-x64.exe` |
| Linux x64 | `Claude-Code-Haha-<版本>-linux-x86_64.AppImage` 或 `...-linux-amd64.deb` |
| Linux ARM64 | `Claude-Code-Haha-<版本>-linux-arm64.AppImage` 或 `...-linux-arm64.deb` |

macOS 首次打开如果提示无法验证开发者或文件损坏，执行：

```bash
xattr -cr /Applications/Claude\ Code\ Haha.app
```

Linux AppImage 首次运行：

```bash
chmod +x Claude-Code-Haha-<版本>-linux-x86_64.AppImage
./Claude-Code-Haha-<版本>-linux-x86_64.AppImage
```

更完整的安装说明见 [桌面端安装指南](../desktop/04-installation.md)。

### 从源码初始化

```bash
bun install
cp .env.example .env
```

然后编辑 `.env`，至少配置一种认证方式：

```bash
ANTHROPIC_AUTH_TOKEN=sk-xxx
ANTHROPIC_BASE_URL=https://api.minimax.io/anthropic
ANTHROPIC_MODEL=MiniMax-M3
ANTHROPIC_DEFAULT_SONNET_MODEL=MiniMax-M3
ANTHROPIC_DEFAULT_HAIKU_MODEL=MiniMax-M2.7-highspeed
ANTHROPIC_DEFAULT_OPUS_MODEL=MiniMax-M3
API_TIMEOUT_MS=3000000
DISABLE_TELEMETRY=1
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1
```

`ANTHROPIC_API_KEY` 和 `ANTHROPIC_AUTH_TOKEN` 二选一即可：

| 变量 | 请求头 |
|------|--------|
| `ANTHROPIC_API_KEY` | `x-api-key` |
| `ANTHROPIC_AUTH_TOKEN` | `Authorization: Bearer` |

配置优先级是：系统环境变量 > `.env` 文件 > `~/.claude/settings.json`。

## 四、模型提供商配置

本项目向上游发送 Anthropic Messages API 请求。Provider 分三类：

| 类型 | 推荐场景 | 配置方式 |
|------|----------|----------|
| Anthropic 兼容接口 | MiniMax、OpenRouter 等直接兼容服务 | 直接设置 `ANTHROPIC_BASE_URL` 和模型名 |
| OpenAI 兼容接口 | OpenAI、DeepSeek、本地 OpenAI-compatible 网关 | 用 LiteLLM 做 Anthropic 协议转换 |
| 桌面端 Provider | 日常图形化使用 | 在 Settings -> Providers 里添加、测试并选择默认模型 |

LiteLLM 代理示例：

```bash
pip install 'litellm[proxy]'
litellm --config litellm_config.yaml --port 4000
```

`.env` 指向代理：

```bash
ANTHROPIC_AUTH_TOKEN=sk-anything
ANTHROPIC_BASE_URL=http://localhost:4000
ANTHROPIC_MODEL=gpt-4o
ANTHROPIC_DEFAULT_SONNET_MODEL=gpt-4o
ANTHROPIC_DEFAULT_HAIKU_MODEL=gpt-4o
ANTHROPIC_DEFAULT_OPUS_MODEL=gpt-4o
```

LiteLLM 配置里建议设置：

```yaml
litellm_settings:
  drop_params: true
```

否则 Anthropic 专有参数可能会被 OpenAI-compatible 服务拒绝。详细说明见 [第三方模型](./third-party-models.md)。

## 五、CLI 操作

### 交互模式

在任意项目目录启动：

```bash
./bin/claude-haha
```

如果已经把 `bin/` 加入 PATH：

```bash
claude-haha
```

入口脚本会切回本仓库根目录执行源码，但把你启动命令时所在目录保存为 `CALLER_DIR`，所以全局使用时仍会以当前项目作为会话工作目录。

### 无头模式

适合脚本、管道、CI 或一次性问题：

```bash
./bin/claude-haha -p "解释这个项目的启动流程"
./bin/claude-haha -p "输出 JSON" --output-format json
./bin/claude-haha -p "逐步输出事件" --output-format stream-json
```

可配合限制项：

```bash
./bin/claude-haha -p "只读分析当前目录" \
  --max-turns 3 \
  --max-budget-usd 0.2 \
  --permission-mode plan
```

### 常用参数

| 参数 | 作用 |
|------|------|
| `[prompt]` | 直接带入首条提示词 |
| `-p, --print` | 输出结果后退出 |
| `--output-format text/json/stream-json` | 无头模式输出格式 |
| `--input-format text/stream-json` | 无头模式输入格式 |
| `--model <model>` | 指定当前会话模型或别名 |
| `--effort low/medium/high/max` | 指定推理努力级别 |
| `--permission-mode <mode>` | 指定权限模式 |
| `--allowed-tools <tools...>` | 允许指定工具 |
| `--disallowed-tools <tools...>` | 禁用指定工具 |
| `--tools <tools...>` | 指定可用工具集合 |
| `--mcp-config <configs...>` | 加载 MCP 配置文件或 JSON |
| `--strict-mcp-config` | 只使用命令行传入的 MCP 配置 |
| `--add-dir <directories...>` | 允许工具访问额外目录 |
| `-c, --continue` | 继续当前目录最近会话 |
| `-r, --resume [value]` | 按会话 ID 或搜索词恢复会话 |
| `--fork-session` | 恢复时新建会话 ID |
| `-w, --worktree [name]` | 为当前会话创建 Git worktree |
| `--tmux` | 搭配 worktree 创建 tmux 会话 |
| `--no-computer-use` | 当前会话关闭 Computer Use |
| `--bare` | 最小化模式，跳过 hooks、LSP、插件同步、自动记忆等 |

### 子命令

| 命令 | 作用 |
|------|------|
| `auth login/status/logout` | 管理 Anthropic 或 OpenAI OAuth 登录 |
| `mcp serve/list/get/remove/add-json/add-from-claude-desktop` | 管理 MCP Server |
| `plugin list/install/uninstall/enable/disable/update` | 管理插件 |
| `plugin marketplace add/list/remove/update` | 管理插件市场 |
| `server` | 启动 Claude Code session server |
| `ssh <host> [dir]` | 通过 SSH 在远端 Linux 主机运行会话 |
| `agents` | 列出可用 Agent 定义 |
| `doctor` | 检查安装健康状态 |
| `update` / `upgrade` | 检查更新 |
| `install [target]` | 安装 native build |

### 降级 Recovery CLI

如果 Ink TUI 无法正常工作：

```bash
CLAUDE_CODE_FORCE_RECOVERY_CLI=1 ./bin/claude-haha
```

## 六、桌面端与 Web UI

### 桌面端日常流程

1. 打开 Claude Code Haha。
2. 进入 Settings -> Providers，添加或选择模型提供商。
3. 点击测试连接，确认 API Key、Base URL、模型映射可用。
4. 点击左侧 `+` 新建会话。
5. 选择工作目录。
6. 输入任务，按 Enter 发送，Shift + Enter 换行。
7. 遇到权限请求时按需选择允许、一直允许或拒绝。
8. 在右侧或消息详情中查看工具调用、Diff、命令输出和文件改动。

桌面端核心区域：

| 区域 | 作用 |
|------|------|
| 左侧栏 | 会话列表、项目筛选、搜索、设置、定时任务 |
| 顶部标签栏 | 多会话标签切换、关闭、拖拽排序 |
| 中央聊天区 | 消息、工具调用、权限请求、附件、斜杠命令 |
| 状态栏 | 当前项目和模型 |
| Settings | Providers、Adapters、Skills、Agents、Computer Use、通用设置 |

### Web UI 开发模式

桌面端安装失败或需要本地调试时，可以分开启动服务端和前端：

```bash
SERVER_PORT=3456 bun run src/server/index.ts
```

另开一个终端：

```bash
cd desktop
bun run dev --host 127.0.0.1 --port 2024
```

浏览器打开：

```text
http://127.0.0.1:2024
```

### 桌面端开发脚本

```bash
cd desktop
bun install
bun run dev
bun run build
bun run test
bun run lint
bun run electron:dev
```

打包相关脚本：

```bash
cd desktop
bun run electron:package
bun run build:macos-arm64
bun run build:windows-x64
bun run build:linux-x64
```

## 七、日常功能操作

### 权限模式

| 模式 | 说明 | 适用场景 |
|------|------|----------|
| `default` / 询问权限 | 每个敏感操作都确认 | 默认推荐 |
| `acceptEdits` / 自动接受 | 自动允许编辑类操作 | 信任文件修改，但仍关注命令 |
| `plan` / 计划模式 | 只产出计划，不执行修改 | 评审方案、避免误改 |
| `bypassPermissions` / 绕过权限 | 自动允许全部操作 | 只适合隔离沙箱或完全可信环境 |

CLI 示例：

```bash
./bin/claude-haha --permission-mode plan
./bin/claude-haha --dangerously-skip-permissions
```

### 斜杠命令

在 CLI 或桌面端输入框中输入 `/` 触发命令菜单。常见用法：

| 命令 | 用途 |
|------|------|
| `/help` | 查看可用命令 |
| `/commit` | 生成或执行提交相关流程 |
| `/review` | 代码审查 |
| `/memory` | 管理记忆 |
| `/model` | 切换或查看模型 |
| `/cost` / `/usage` | 查看用量 |
| `/status` | 查看当前状态 |
| `/mcp` | 管理 MCP |
| `/plugin` | 管理插件 |

实际可用命令会受构建特性、Provider、插件、Skills、MCP 和当前模式影响，以 `/help` 显示为准。

### 文件和附件

桌面端支持：

| 操作 | 方法 |
|------|------|
| 引用文件 | 输入 `@` 搜索文件 |
| 触发命令 | 输入 `/` 搜索斜杠命令 |
| 粘贴图片 | 在输入框中粘贴剪贴板图片 |
| 拖拽附件 | 把文件拖到输入区域 |
| 手动选择 | 点击输入区附件按钮 |

## 八、H5 远程访问

H5 访问适合在手机或受控团队网络里访问当前桌面端服务。它不是公开 SaaS 登录系统，任何拿到 Token 的人都能访问核心聊天能力。

开启步骤：

1. 桌面端进入 Settings -> General -> H5 访问。
2. 打开启用 H5 访问。
3. 生成 Token，并立即保存。Token 明文只显示一次。
4. 填写允许来源，例如 `http://192.168.1.20:5173` 或 `https://cc.example.com`。
5. 使用生成的 H5 URL，或手动在浏览器输入 Server URL 和 Token。

反向代理时需要转发：

| 路径 | 用途 |
|------|------|
| `/api/*` | REST API |
| `/proxy/*` | 代理请求 |
| `/ws/*` | WebSocket |

安全建议：

- 不要使用通配 CORS 来源。
- 不要把 Token 发到公开渠道。
- 禁用 H5 或重新生成 Token 后，旧 Token 会失效。
- 只在可信网络或自己的 HTTPS 域名后使用。

详细说明见 [H5 访问](../desktop/06-h5-access.md)。

## 九、IM 接入

IM 接入通过桌面端配置、本地 server 和 `adapters/` 进程桥接到 Claude 会话。

真实链路：

```text
Desktop Settings -> /api/adapters -> ~/.claude/adapters.json
adapters/<platform>/index.ts -> /api/sessions -> /ws/:sessionId
Claude Code session -> IM 用户
```

### 配置流程

1. 打开桌面端 Settings -> IM 接入。
2. 填写 `serverUrl` 和 `defaultProjectDir`。
3. 填入平台凭据，或按平台要求扫码绑定。
4. 设置 `allowedUsers`，或生成配对码。
5. 启动对应 adapter。
6. 在 IM 私聊里发送配对码。
7. 配对成功后直接发送自然语言消息。

### 手动启动 Adapter

发布版桌面端会尝试自动拉起 sidecar；源码开发或单独调试时手动运行：

```bash
cd adapters
bun install
bun run telegram
bun run feishu
bun run wechat
bun run dingtalk
bun run whatsapp
```

### IM 常用命令

| 命令 | 作用 |
|------|------|
| `/help` 或 `帮助` | 查看可用命令 |
| `/new [项目]` 或 `新会话` | 新建会话 |
| `/projects` 或 `项目列表` | 查看最近项目 |
| `/stop` 或 `停止` | 停止当前生成 |

授权规则：

- `allowedUsers` 和 `pairedUsers` 取并集。
- 两者都为空时默认拒绝访问。
- 配对码 60 分钟有效，一次性使用。
- 同一用户 5 分钟内最多失败 5 次。

详细说明见 [IM 接入](../im/)。

## 十、本地数据与配置

| 路径 | 内容 | 注意事项 |
|------|------|----------|
| `.env` | 当前源码目录的环境变量 | 不要提交密钥 |
| `~/.claude/settings.json` | 用户级设置和 env | 保留未知字段，避免手工覆盖 |
| `~/.claude/projects/**/*.jsonl` | 会话转录记录 | 不要随意修改或删除 |
| `~/.claude/cc-haha/providers.json` | 桌面端 Provider 配置 | 包含模型提供商信息 |
| `~/.claude/cc-haha/settings.json` | 桌面端设置、H5 Token 哈希等 | H5 Token 明文不会保存 |
| `~/.claude/adapters.json` | IM 平台配置和配对状态 | API 返回时敏感字段会脱敏 |
| `~/.claude/adapter-sessions.json` | IM chat 到 Claude session 的映射 | Adapter 重启后用于恢复会话 |
| `~/.claude/im-downloads/` | IM 附件下载缓存 | 过期文件会被清理 |
| `.mcp.json` | 项目级 MCP 配置 | 只在可信项目里运行健康检查 |

## 十一、本地验证

### 按改动面选择检查

| 改动面 | 推荐命令 |
|--------|----------|
| 文档 | `bun run check:docs` |
| Server / API / Provider / MCP | `bun run check:server` |
| Desktop UI / store / API | `bun run check:desktop` |
| IM Adapter | `bun run check:adapters` |
| Electron / sidecar / packaging | `bun run check:native` |
| 持久化格式 | `bun run check:persistence-upgrade` |
| PR-ready | `bun run verify` |
| 覆盖率 | `bun run check:coverage` |

普通本地小改动不需要默认跑完整 `verify`。PR-ready、push-ready、mergeable 或 release-ready 前再跑完整门禁。

### 文档预览

```bash
bun run docs:dev
bun run docs:build
bun run docs:preview
```

注意：`bun run check:docs` 会执行 `npm ci`，会重建根目录 `node_modules`。不要和依赖同一棵 `node_modules` 的长任务并行运行。

## 十二、常见排障

| 现象 | 可能原因 | 处理 |
|------|----------|------|
| `bun: not found` | 未安装 Bun 或 PATH 未生效 | 安装 Bun，重开终端，确认 `bun --version` |
| `Cannot find package 'bundle'` | Bun 版本过低 | 运行 `bun upgrade` |
| `undefined is not an object (evaluating 'usage.input_tokens')` | `ANTHROPIC_BASE_URL` 返回的不是 Anthropic 协议 JSON | 检查 Base URL，必要时使用 LiteLLM |
| LiteLLM 报参数不支持 | Anthropic 专有参数未丢弃 | 在 LiteLLM 配置里设置 `drop_params: true` |
| 桌面端无法连接服务端 | server 未启动、端口不一致或被防火墙拦截 | 检查 `SERVER_PORT`、前端配置和服务端日志 |
| H5 Token 无效 | Token 已重新生成、输入错误或已禁用 H5 | 重新生成 Token 并更新浏览器保存值 |
| H5 被 CORS 拦截 | 当前前端来源未加入允许来源 | 在 H5 设置里加入准确 origin |
| IM 收不到消息 | Adapter 未启动、凭据错误、未配对或用户不在 allowlist | 检查 `~/.claude/adapters.json`、adapter 日志和配对状态 |
| 权限请求太多 | 当前是默认询问模式 | 对可信任务使用 `acceptEdits` 或会话内“一直允许” |
| 模型工具调用效果差 | 模型能力不足或协议转换不完整 | 换更强模型，检查 LiteLLM/tool_use 兼容性 |

## 十三、交接清单

当你把一次修改交给维护者时，至少说明：

1. 改动面：`desktop`、`server`、`adapter`、`native`、`docs`、`provider/runtime`、`agent-loop` 或 `release`。
2. 改了哪些文件。
3. 运行了哪些定向测试或检查。
4. 没有运行哪些完整门禁，以及原因。
5. 剩余风险和回滚方式。

如果要声称 PR-ready、push-ready、mergeable 或 release-ready，还需要附上 `bun run verify`、覆盖率报告、必要的 E2E/live evidence 或明确 blocker。

## 相关文档

- [快速开始](./quick-start.md)
- [环境变量](./env-vars.md)
- [第三方模型](./third-party-models.md)
- [全局使用](./global-usage.md)
- [桌面端快速上手](../desktop/01-quick-start.md)
- [桌面端安装指南](../desktop/04-installation.md)
- [IM 接入](../im/)
- [Computer Use](../features/computer-use.md)
- [贡献与质量门禁](./contributing.md)
- [项目结构](../reference/project-structure.md)
