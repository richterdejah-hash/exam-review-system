<div align="center">

# 🎓 公考全流程智能复习系统

**覆盖笔试到面试的完整备考闭环 · AI 驱动 · 开源自用**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=white)](https://react.dev)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-Welcome-brightgreen.svg)](CONTRIBUTING.md)

[功能概览](#-功能概览) · [快速开始](#-快速开始) · [技术架构](#-技术架构) · [项目结构](#-项目结构) · [文档](#-文档) · [贡献指南](CONTRIBUTING.md)

</div>

---

## 📖 项目简介

本项目是一个面向公务员考试的全流程智能备考系统，不是单一的行测刷题工具。

系统围绕 **"笔试上岸 + 面试通关"** 设计，覆盖从岗位选择、学习计划、行测训练、申论训练、时政素材积累、模考复盘到面试训练的完整备考闭环：

```
选岗 → 制定计划 → 行测训练 → 申论训练 → 模考复盘 → 进面准备 → 面试训练 → 最终上岸
```

### ✨ 亮点

- 🤖 **AI 深度集成** — 10 个场景接入 DeepSeek API，涵盖讲题、批改、复盘、教练
- 🎥 **面试视频评分** — MediaPipe 前端实时检测 + WebSocket 实时传输，文本评分与视频评分融合
- 📊 **多维数据可视化** — 雷达图、趋势图、模块统计，全面掌握学习状态
- 🔐 **多用户隔离** — Token 会话认证 + 数据隔离，支持管理员和普通用户
- 🐳 **一键部署** — Docker Compose 开箱即用
- 🔌 **智能降级** — 无 API 密钥时自动使用本地规则，不断流程

---

## 🗂 功能概览

| 模块 | 功能 | AI 集成 |
|------|------|---------|
| 🏠 **学习看板** | 每日概览、计划任务勾选、公告提醒 | ✅ AI 教练快照 |
| 👤 **备考档案** | 目标设置、水平评估、能力画像 | ✅ 能力画像生成 |
| 📋 **岗位管理** | 岗位 CRUD、冲稳保分析 | ✅ AI 岗位分析 |
| 📢 **公告提醒** | 考试节点 CRUD、30 天提醒 | — |
| 🧠 **行测训练** | 专项训练、错题复盘、模块统计 | ✅ AI 讲题 |
| ✍️ **申论批改** | 答案提交、多维度 AI 批改 | ✅ AI 申论批改 |
| 📚 **素材库** | 素材 CRUD、收藏管理 | — |
| 🔥 **时政热点** | 热点 CRUD、AI 解读 | ✅ AI 热点解读 |
| 📖 **知识库** | 分类筛选、关键词搜索、条目 CRUD | — |
| 📈 **数据看板** | 学习趋势、模块统计、分类分布 | — |
| 🎯 **专业科目** | 专项题、速记卡、AI 讲解 | ✅ AI 专业讲解 |
| 📝 **模考复盘** | 模考记录、分析报告 | ✅ AI 模考复盘 |
| 🎤 **面试训练** | 文字作答、视频评分、雷达图 | ✅ AI 面试评分 + 视频评分 |
| 🔄 **学习复盘** | 每日/每周复盘、周汇总 | — |
| 💡 **AI 教练** | 自由对话、每日建议、数据备份 | ✅ AI 对话教练 |

---

## 🚀 快速开始

### 环境要求

- Python 3.11+
- Node.js 18+
- MySQL 8.0+（本地 Docker 默认账号密码为 `root/root`）
- SQLite 仅作为旧数据迁移来源

### 方式一：本地开发

**1. 准备 MySQL**

使用本项目的 Docker MySQL：

```bash
docker compose up -d mysql
```

也可以使用本机 MySQL，先创建数据库：

```sql
CREATE DATABASE IF NOT EXISTS exam_review
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;
```

默认连接地址：

```env
DATABASE_URL=mysql://root:root@127.0.0.1:3306/exam_review?charset=utf8mb4
```

**2. 启动后端**

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

后端地址：`http://127.0.0.1:8000`
API 文档：`http://127.0.0.1:8000/docs`

**3. 启动前端**

```bash
cd frontend
npm install
npm run dev
```

前端地址：`http://127.0.0.1:5173`

**4. 登录系统**

默认账号：`admin@example.com` / `admin123456`

> ⚠️ 正式使用前建议修改 `backend/.env` 中的默认账号密码。

**5. 配置 AI（可选）**

```bash
cp backend/.env.example backend/.env
# 编辑 .env，填写 DeepSeek API Key
```

不配置密钥时系统不会报错，会自动使用本地规则建议。

### 方式二：Docker 部署

```bash
docker compose up -d --build
```

前端访问：`http://127.0.0.1:5173`

### 旧 SQLite 数据迁移到 MySQL

如果已有 `backend/data/exam_review.db` 旧数据，重新生成 MySQL 原生 dump 后导入：

```bash
python backend/scripts/sqlite_to_mysql_dump.py \
  --sqlite backend/data/exam_review.db \
  --output output/mysql/exam_review_mysql_dump.sql \
  --drop

mysql -u root -proot exam_review < output/mysql/exam_review_mysql_dump.sql
```

---

## 🏗 技术架构

| 层级 | 技术选型 | 说明 |
|------|---------|------|
| 前端 | React 19 + Vite | 单页应用，MediaPipe 视频检测 |
| 后端 | Python + FastAPI | RESTful API，WebSocket 实时通信 |
| 数据库 | MySQL 8.x | 运行时默认数据库，SQLite 仅用于旧数据迁移 |
| AI | DeepSeek API | 讲题、批改、复盘、教练 |
| 部署 | Docker Compose + Nginx | 一键容器化部署 |

---

## 📁 项目结构

```
exam-review-system/
├── README.md                    # 项目说明
├── CHANGELOG.md                 # 版本日志
├── CONTRIBUTING.md              # 贡献指南
├── LICENSE                      # MIT 许可证
├── docker-compose.yml           # Docker 编排
├── docs/
│   ├── api-design.md            # API 接口设计
│   ├── database-design.md       # 数据库设计
│   ├── deployment.md            # 部署说明
│   ├── development-plan.md      # 开发计划
│   └── mysql-migration.md       # MySQL 迁移方案
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 主路由
│   │   ├── database.py          # MySQL 连接层与初始化
│   │   ├── mysql_schema.py      # MySQL 原生 Schema
│   │   └── ai_service.py        # AI 服务封装
│   ├── scripts/                 # 数据导入/迁移脚本
│   ├── data/                    # 旧 SQLite 数据迁移来源
│   ├── tests/                   # 后端烟测
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── App.jsx              # 主应用组件
    │   ├── api.js               # API 封装层
    │   ├── styles.css            # 全局样式
    │   ├── main.jsx             # 入口文件
    │   └── components/
    │       ├── DashboardCockpit.jsx   # 上岸驾驶舱首页
    │       └── DataVisualization.jsx  # 数据可视化
    ├── tests/                   # 前端页面测试
    ├── Dockerfile
    ├── nginx.conf
    └── package.json
```

---

## 📊 项目规模

| 指标 | 数量 |
|------|------|
| 后端 API 端点 | 78 个 |
| 数据库表 | 20 个 |
| 前端页面 | 15 个 |
| AI 集成场景 | 10 个 |
| 核心源码 | ~8,000 行 |
| 文档 | ~1,800 行 |

---

## 📚 文档

| 文档 | 说明 |
|------|------|
| [API 接口设计](docs/api-design.md) | 全部 RESTful 端点定义 |
| [数据库设计](docs/database-design.md) | 20 张表结构与索引 |
| [部署说明](docs/deployment.md) | Docker 与本地部署 |
| [开发计划](docs/development-plan.md) | 三阶段开发路线图 |
| [MySQL 迁移](docs/mysql-migration.md) | SQLite → MySQL 方案 |
| [版本日志](CHANGELOG.md) | 各版本变更记录 |
| [贡献指南](CONTRIBUTING.md) | 如何参与开发 |

---

## 🛡 安全说明

- ❌ 不在代码中硬编码 API Key
- ✅ `.env.example` 只保留占位符
- ✅ 后端日志不输出 Token、密码、手机号
- ✅ 用户输入做参数校验
- ✅ 删除操作优先逻辑删除
- ✅ 生产环境关闭详细错误堆栈

---

## 📜 许可证

本项目基于 [MIT License](LICENSE) 开源。

---

<div align="center">

**如果这个项目对你有帮助，欢迎 ⭐ Star 支持！**

</div>
