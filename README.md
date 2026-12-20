<div align="center">

# 问砺

**AI 技术面试训练**

连续追问 · 可控问题预算 · 手撕代码 · 完整过程回看

[![CI](https://github.com/BarbaraXXX/InterviewLG/actions/workflows/ci.yml/badge.svg)](https://github.com/BarbaraXXX/InterviewLG/actions/workflows/ci.yml)
[![Version](https://img.shields.io/badge/version-v1.14.2-blue)](docs/git-version-history.md)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Node](https://img.shields.io/badge/Node.js-22.13+-339933?logo=node.js&logoColor=white)](https://nodejs.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

</div>

---

## 简介

问砺是一个面向校招技术岗位求职者的模拟面试训练系统。它通过连续对话模拟技术面试中的思考与表达过程，会沿着项目经历、技术选择和每一次回答继续追问，帮助使用者把掌握的知识逐渐练成能够讲清原理、说明取舍、应对深入追问的表达能力。

### 为什么选择问砺

- **真实对话式面试**：不是单轮问答，是多轮深度对话。Agent 会根据你的回答质量调整追问深度，回答浅了就追问，答得好就推进到下一话题。
- **相关问题参考**：在题库存在足够相关内容时，通过语义检索为当前问题提供参考；召回不足时自动降级，不强行注入低相关题目。
- **手撕代码平台**：标准与深入档包含代码题，支持 Python / Java / C++ / JavaScript / TypeScript 等语言的书写、提交和继续讨论；当前不提供在线编译或自动判题。
- **技术方向预设**：提供后端、前端、全栈、算法、嵌入式、DevOps、数据、安全等方向配置，也支持自定义方向。
- **JD 定制面试**：贴入目标岗位 JD，LLM 自动结构化并调整面试侧重，针对性训练。
- **可控问题预算**：支持精简 6 题、标准 10 题、深入 15 题三档；标准和深入档包含手撕代码，并可选择引导、标准、压力三种强度。
- **完整工程化**：JWT 鉴权、SSE 流式、SQLite 持久化、Docker 一键部署、Nginx 反代 + Let's Encrypt 自动续期，生产级开箱即用。

---

## 功能预览

访问根路径即可浏览问砺的公开产品首页；登录后可进入工作台，完成面试配置、连续问答、代码提交与历史过程回看。公开页面不直接使用包含账号或真实练习内容的工作区截图。

**核心特性一览**：

- 🎙 **流式 SSE 输出**：token 级实时流式，对话体验丝滑
- 🧠 **三级记忆系统**：话题摘要 / 滚动摘要 / 用户级跨会话偏好
- 🎯 **多阶段状态机**：opening → project → technical → coding → summary，自动推进
- 🧭 **版本化面试计划**：新会话保存 Blueprint，以问题数控制阶段预算、训练重点和手撕环节
- 📚 **RAG 检索增强**：基于真实面经 QuestionCard 的语义检索，按领域过滤
- 🔧 **MCP 工具集成**：支持 HTTP / stdio MCP server，工具可插拔
- 📝 **JD 智能解析**：LLM 结构化 JD，沙箱式注入系统提示词
- 🎤 **语音输入**：支持 OpenAI 兼容 / DashScope+OSS 语音转写
- 🛡 **生产级安全**：HttpOnly cookie + 邀请码 + 限流 + 严格 CSP + HSTS
- 📊 **管理后台**：在线用户、活跃会话、日活统计、7 天趋势
- 📱 **响应式设计**：移动端底部导航 + 桌面端三栏布局

---

## 架构

```
┌─────────────┐     ┌──────────────────┐     ┌──────────────────┐
│   浏览器     │────▶│  interview-agent │────▶│ interview-vectordb│
│  React SPA  │◀────│  FastAPI :8000   │◀────│  FastAPI :9000    │
│             │     │                  │     │  + MCP :9000/mcp  │
│             │     │  LangGraph Agent │     │  ProfileDB (JSON) │
│             │     │  JWT Auth        │     │  SQLite 向量检索  │
│             │     │  SQLite WAL      │     │  LLM 聚合         │
└─────────────┘     └──────────────────┘     └──────────────────┘
                            │
                            ▼ HTTP / MCP
                     外部 MCP 工具（可选）
```

**核心数据流**：

1. 前端选择领域 / 难度 / JD / 偏好 → `POST /api/sessions` 创建会话
2. Agent 调 vectordb 拉取 Profile → LLM 结构化 JD → 注入系统提示词
3. 面试全程由 LangGraph Agent 驱动：每轮组装上下文（消息 + 滚动摘要 + 状态 + 记忆 + 阶段控制 + RAG 卡片）→ SSE 流式输出
4. 新会话由 Blueprint Controller 按问题预算确定下一阶段；每轮回复后同步完成 Topic / 回答质量评估，必要时生成话题摘要，再允许进入下一题
5. 会话结束后台触发用户偏好记忆合并：把本会话话题摘要合并为跨会话用户偏好画像

更详细的架构与模块设计见 [docs/Trae/CodeWiki.md](docs/Trae/CodeWiki.md)。

---

## 快速开始

### 前置条件

- Python 3.12+，[uv](https://docs.astral.sh/uv/)
- Node.js 22.13+
- DeepSeek API Key（或其他 OpenAI 兼容 LLM）

### 1. 配置环境变量

```bash
# interview-vectordb/.env
cp interview-vectordb/.env.example interview-vectordb/.env
# 编辑 LLM_API_KEY 填入 DeepSeek API Key

# interview-agent/.env
cp interview-agent/.env.example interview-agent/.env
# 编辑 LLM_PROVIDERS 填入 API Key 与 provider 配置
```

### 2. 启动 vectordb（先启动）

```bash
cd interview-vectordb
uv sync
uv run interview-vectordb         # REST + MCP 服务 :9000
```

### 3. 导入面经 & 生成 Profile（可选）

```bash
# 准备面经 JSON（参考 interview-vectordb/src/interview_vectordb/schema.py 的 InterviewExperience）
uv run interview-vectordb import /path/to/experiences/
uv run interview-vectordb regen     # LLM 聚合生成 Profile
uv run interview-vectordb list      # 查看已生成 Profile
```

### 4. 构建并启动 Agent

```bash
cd interview-agent
uv sync
cd web && npm install && npm run build && cd ..   # 构建前端
uv run interview-agent-server                     # FastAPI :8000
```

### 5. 访问

浏览器打开 http://localhost:8000

### CLI 模式（无前端，快速验证）

```bash
cd interview-agent
uv run interview-agent             # 交互式 CLI 面试
```

---

## 生产部署

### 前置条件

- **服务器**：最低 1 核 2G（建议加 2G swap），推荐 2 核 4G
- **域名**：已备案，DNS 解析到服务器 IP
- **端口**：安全组放行 80（HTTP）与 443（HTTPS）
- **Docker** + Docker Compose 已安装

### 一键部署

```bash
git clone git@github.com:BarbaraXXX/InterviewLG.git
cd InterviewLG
cp interview-agent/.env.example interview-agent/.env
vim interview-agent/.env            # 填齐下方配置项
```

**必填配置项**（`deploy.sh` 会强制校验）：

| 配置项 | 说明 | 生成方式 |
|---|---|---|
| `LLM_PROVIDERS` | LLM API 配置（JSON） | 填入 DeepSeek API Key |
| `AUTH_SECRET_KEY` | JWT 签名密钥 | `python3 -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `AUTH_INVITE_CODE` | 注册邀请码（逗号分隔多个） | 自定义 |
| `VECTORDB_ADMIN_TOKEN` | VectorDB 写接口管理令牌 | `python3 -c "import secrets; print(secrets.token_urlsafe(32))"` |
| `EMBEDDING_PROVIDER` | 查询向量 Provider，必须与已导入索引一致 | 生产题库使用 `dashscope` |
| `EMBEDDING_API_KEY` | DashScope Embedding API Key | 配置具有 `text-embedding-v4` 权限的 Key |
| `SERVER_CORS_ORIGINS` | CORS 允许的来源 | `https://你的域名` |
| `SSL_DOMAIN` | 你的域名 | `你的域名` |
| `SSL_EMAIL` | Let's Encrypt 通知邮箱 | `admin@你的域名` |
| `PYPI_INDEX_URL` | Docker 构建 Python 依赖源（国内服务器建议配置镜像） | `https://pypi.tuna.tsinghua.edu.cn/simple` |

部署：

```bash
cd interview-agent/deploy
bash deploy.sh
```

`deploy.sh` 自动完成：校验配置 → 创建目录 → `envsubst` 生成 nginx 配置 → 首次运行时申请 SSL 证书 → 构建 Docker 镜像 → 启动 app / vectordb / nginx / certbot 全部服务。

> VectorDB 会校验运行时 embedding Provider、模型与维度是否和题库索引一致。不一致时健康检查和检索接口会返回 503，避免把错误召回结果注入面试上下文。

部署完成后访问 `https://你的域名`。Certbot 容器每 12 小时检查是否需要续签。使用 systemd 的 Linux 服务器以 root 执行 `deploy.sh` 时还会安装证书检查定时器。

### 已部署站点启用证书自动重载

拉取新代码后，可在 Docker 宿主机单独安装或更新定时任务。安装会立即检查一次，并为现有 Certbot 容器设置自动重启策略，无需重建应用镜像。

```bash
cd interview-agent/deploy
sudo bash install-cert-reload.sh
systemctl list-timers --all wenli-cert-reload.timer
sudo journalctl -u wenli-cert-reload.service -n 20 --no-pager
```

任务每 5 分钟从 `interview-agent-nginx` 读取单域名配置及公开证书链，用宿主机的 OpenSSL 校验域名、有效期和信任链，再通过带 SNI 的本机 443 端口握手比对证书指纹。发现差异后执行 `nginx -t`，通过后发送平滑重载信号，用新连接再次验证。失败会记录到系统日志，下轮重试。

安装副本位于 `/usr/local/libexec/wenli-cert-reload`，更新脚本后需重新安装。若需停用，执行 `sudo systemctl disable --now wenli-cert-reload.timer`。没有 systemd 的主机可用现有调度器每 5 分钟执行 `bash nginx/check-certificate.sh`，运行账号需要有 Docker 权限。

### 更新部署

```bash
cd /path/to/InterviewLG
git pull origin main
cd interview-agent/deploy
bash deploy.sh
```

> ⚠️ **务必用 `bash deploy.sh`**，不要手动 `docker compose build/up`——手动操作不会执行 `envsubst` 域名替换，也更容易在小内存机器上触发 OOM。

### 服务管理

```bash
cd interview-agent/deploy

docker compose logs -f app           # 后端日志
docker compose logs -f nginx         # 反向代理日志
docker compose restart app           # 重启单个服务
docker compose down                  # 停止全部
```

### 常见问题

<details>
<summary><b>部署后无法访问 HTTPS</b></summary>

确认安全组放行了 80 和 443 端口。
</details>

<details>
<summary><b>nginx 报错 <code>cannot load certificate //fullchain.pem</code></b></summary>

`.env` 变量未被 `envsubst` 替换，用 `bash deploy.sh` 重新部署即可。
</details>

<details>
<summary><b>构建时服务器卡死或 SSH 断开</b></summary>

内存不足被 OOM killer。加 swap 后再构建：

```bash
sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile
sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```
</details>

<details>
<summary><b>注册报错 <code>Permission denied: /app/data/interview.db</code></b></summary>

`data/` 目录权限问题。不要用 `chmod 777`，让当前部署用户拥有数据目录：

```bash
sudo mkdir -p /path/to/InterviewLG/data
sudo chown -R "$USER:$USER" /path/to/InterviewLG/data
chmod 750 /path/to/InterviewLG/data
```
</details>

<details>
<summary><b>证书已存在但 nginx 不加载</b></summary>

先检查容器内的证书和任务日志。如果磁盘证书有效，手动触发一次检查即可。若磁盘证书本身已经过期，请先检查 Certbot 日志和 HTTP 验证路径，再通过容器执行续期。

```bash
sudo docker compose exec -T certbot certbot certificates
sudo docker compose logs --tail=50 certbot
sudo systemctl start wenli-cert-reload.service
sudo journalctl -u wenli-cert-reload.service -n 20 --no-pager
```
</details>

---

## 项目结构

```
InterviewLG/
├── interview-agent/          # 面试 Agent 主服务（FastAPI + LangGraph + React）
│   ├── src/interview_agent/   # Python 后端
│   ├── web/                    # React SPA
│   ├── deploy/                 # Docker Compose + Nginx + deploy.sh
│   └── tests/
├── interview-vectordb/        # 面经偏好与检索服务（FastAPI + FastMCP）
│   ├── src/interview_vectordb/
│   └── tests/
├── interview-tester/          # 自动化评测（CLI + Web + 套件）
│   ├── src/interview_tester/
│   ├── suites/*.yaml           # 预置测试套件
│   └── web/index.html          # 单文件 SPA
├── coding-problems/           # 离线编程题生成流水线
│   └── src/coding_problem_pipeline/
├── rag-data-pipeline/         # 离线 RAG 数据采集流水线
│   ├── src/rag_data_pipeline/
│   └── config/xiaolin_sources.json
├── docs/                       # 文档
├── scripts/check.sh            # 全工程统一检查脚本
└── .github/workflows/ci.yml    # CI 流水线
```

### 各模块职责

| 模块 | 职责 |
|---|---|
| **interview-agent** | 面试主流程编排：LangGraph Agent、FastAPI HTTP/SSE、JWT 鉴权、SQLite 持久化、手撕代码平台、MCP 工具、RAG、多级记忆、状态机、JD 解析、语音转写 |
| **interview-vectordb** | 面经偏好服务：LLM 聚合 Profile、QuestionCard 语义检索、CodingProblem 结构化 + 语义检索，REST + MCP 双协议 |
| **interview-tester** | 自动化评测：5 种行为风格的模拟候选人与 Agent 对战，独立评估 LLM 输出八维评分 |
| **coding-problems** | 离线编程题生成：基于低风险索引用 LLM 原创生成 CodingProblem JSONL，人工复核后导入 vectordb |
| **rag-data-pipeline** | 离线 RAG 数据采集：抓取公开面试题页面，清洗、分块、LLM 抽取 QuestionCard |

---

## 技术栈

### 后端

| 类别 | 技术 |
|---|---|
| 语言 | Python 3.12 |
| 包管理 | [uv](https://docs.astral.sh/uv/) |
| Web 框架 | FastAPI + uvicorn |
| Agent 框架 | LangGraph + LangChain |
| LLM | DeepSeek / OpenAI 兼容 API |
| MCP | mcp + langchain-mcp-adapters |
| 数据库 | SQLite（aiosqlite，WAL 模式） |
| 鉴权 | JWT（PyJWT）+ bcrypt |
| 限流 | slowapi |
| 向量检索 | SQLite + 自实现余弦相似度 |
| 语音 | OpenAI 兼容 / DashScope + 阿里云 OSS |
| Token 计数 | tiktoken |

### 前端

| 类别 | 技术 |
|---|---|
| 框架 | React 19 + TypeScript 6 |
| 构建 | Vite 8 |
| 路由 | react-router-dom 7 |
| 代码编辑器 | CodeMirror 6 |
| Markdown | react-markdown + KaTeX |
| 图标 | lucide-react |
| 测试 | node:test |

### 部署

| 类别 | 技术 |
|---|---|
| 容器 | Docker + Docker Compose |
| 反向代理 | Nginx（含限流 + 安全头） |
| 证书 | Let's Encrypt + certbot |
| CI | GitHub Actions |

---

## 文档

- [Code Wiki](docs/Trae/CodeWiki.md) — 完整的代码结构与模块设计文档
- [开发规范](docs/code-style.md) — 代码风格与约定
- [发布清单](docs/release-checklist.md) — 发布前检查清单
- [版本历史](docs/git-version-history.md) — 版本变更记录
- [贡献指南](CONTRIBUTING.md) — 参与贡献方式

---

## 开发

### 本地检查

```bash
# 单包检查（在对应目录下）
cd interview-agent && uv run ruff check src tests && uv run pytest
cd interview-vectordb && uv run ruff check src tests && uv run pytest
cd interview-tester && uv run ruff check src tests && uv run pytest

# 前端
cd interview-agent/web && npm run lint && npm run build

# 全工程一键检查
bash scripts/check.sh
CHECK_FORMAT=1 bash scripts/check.sh             # 含格式检查
ISOLATED_UV_CACHE=1 bash scripts/check.sh        # 隔离 uv 缓存
```

### 离线数据生产

```bash
# 编程题生成
cd coding-problems
python3 run.py generate --input data/input/hot100_index.jsonl
python3 run.py validate --input data/generated/hot100_generated.jsonl
# 人工复核后
python3 run.py promote --input data/generated/hot100_generated.jsonl

# RAG 卡片抽取
cd rag-data-pipeline
python3 run.py all                # fetch + build + split
# 可选：python3 run.py enrich    # 二次 LLM 归一化

# 导入 vectordb
cd interview-vectordb
uv run interview-vectordb import-coding-problems ../coding-problems/data/reviewed
uv run interview-vectordb import-cards ../rag-data-pipeline/data/output/question_cards
```

### 自动化评测

```bash
cd interview-tester
uv sync
uv run interview-tester --domain backend --difficulty mid --candidate-level mid
uv run interview-tester --suite suites/quick_coverage.yaml    # 跑预置套件
uv run interview-tester-server                                 # Web UI :8765
```

详见 [贡献指南](CONTRIBUTING.md)。

---

## 路线图

- [x] LangGraph Agent + SSE 流式对话
- [x] JWT 鉴权 + 邀请码
- [x] 多阶段状态机 + 三级记忆
- [x] 手撕代码平台 + Hot100 题库
- [x] RAG 检索 + 面经偏好聚合
- [x] MCP 工具集成
- [x] 语音输入
- [x] 管理后台监控
- [x] 移动端响应式
- [x] Docker 一键部署 + 自动 HTTPS
- [ ] 多 worker 部署支持
- [ ] 用户级 LLM 配额
- [ ] 自动数据备份
- [ ] 更多领域面经接入
- [ ] 国际化（i18n）

---

## 贡献

欢迎 Issue 和 PR！参与方式见 [CONTRIBUTING.md](CONTRIBUTING.md)。

开发在 `develop` 分支进行，发布合并到 `main`。提 PR 前请运行 `bash scripts/check.sh` 确保通过检查。

### 评审重点

- 用户数据泄漏与会话 / 账号安全
- 公站劫持或不安全的反向代理行为
- 小规格服务器（2 核 2G / 4G）资源占用
- 面试状态 / 记忆 / RAG / 手撕代码流程完整性
- 前端构建与 TypeScript 回归

---

## License

[MIT License](LICENSE) - Copyright (c) 2026 BarbaraXXX

---

<div align="center">

如果这个项目对你有帮助，欢迎 ⭐ Star 支持！

</div>
