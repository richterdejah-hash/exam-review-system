# Contributing Guide

感谢你考虑为 **公考全流程智能复习系统** 贡献代码！

## 📋 目录

- [行为准则](#行为准则)
- [如何贡献](#如何贡献)
- [开发环境搭建](#开发环境搭建)
- [代码规范](#代码规范)
- [提交规范](#提交规范)
- [Pull Request 流程](#pull-request-流程)
- [问题反馈](#问题反馈)

---

## 行为准则

本项目采用贡献者公约作为行为准则。参与此项目即表示你同意遵守其条款。请阅读 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) 了解详情。

---

## 如何贡献

### 报告 Bug

如果你发现了 bug，请通过 [GitHub Issues](../../issues) 提交：

1. 使用清晰、描述性的标题
2. 详细描述问题的重现步骤
3. 说明预期行为和实际行为
4. 附上相关的日志或截图

### 提出新功能

如果你有新功能的想法：

1. 先在 Issues 中讨论，确认方向
2. 说明功能的价值和实现思路
3. 等待维护者反馈后再开始开发

### 提交代码

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 编写代码并添加测试
4. 提交更改 (`git commit -m 'feat: add amazing feature'`)
5. 推送分支 (`git push origin feature/amazing-feature`)
6. 提交 Pull Request

---

## 开发环境搭建

### 后端

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# 或 .venv\Scripts\activate  # Windows

pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 前端

```bash
cd frontend
npm install
npm run dev
```

### 测试

```bash
# 后端烟测
python backend/tests/smoke_test.py

# 前端页面测试
cd frontend && npm test
```

---

## 代码规范

### Python

- 使用 Python 3.11+ 特性
- 遵循 PEP 8 风格
- 使用类型注解 (`dict[str, Any]`)
- 函数和类添加 docstring

```python
def get_knowledge_item(item_id: int) -> dict[str, Any]:
    """获取单个知识库条目详情。"""
    # ...
```

### JavaScript/React

- 使用 ES6+ 语法
- 组件使用函数式声明
- Props 解构传递

```jsx
function KnowledgePage({ knowledgeItems, runAction, isAdmin }) {
  // ...
}
```

### 数据库

- 新增表必须有 `id`, `deleted`, `created_at`, `updated_at` 字段
- 删除使用软删除 (`deleted = 1`)
- 关键查询路径添加索引

---

## 提交规范

使用 [Conventional Commits](https://www.conventionalcommits.org/) 格式：

| 类型 | 说明 |
|------|------|
| `feat` | 新功能 |
| `fix` | Bug 修复 |
| `docs` | 文档更新 |
| `style` | 代码格式（不影响功能） |
| `refactor` | 重构 |
| `test` | 测试相关 |
| `chore` | 构建/工具相关 |

示例：

```
feat: add video scoring for interview module
fix: resolve WebSocket connection timeout
docs: update README with deployment guide
refactor: simplify API response structure
```

---

## Pull Request 流程

1. **确保测试通过** — 运行 `npm test` 和 `python backend/tests/smoke_test.py`
2. **更新文档** — 如有 API 变更，更新 `docs/api-design.md`
3. **添加 CHANGELOG** — 在 `CHANGELOG.md` 的 `[Unreleased]` 部分记录变更
4. **填写 PR 模板** — 说明变更内容和测试方法
5. **等待审核** — 维护者会尽快回复

---

## 问题反馈

如果你在使用过程中遇到问题：

1. 查看 [FAQ](../../wiki/FAQ)（如有）
2. 搜索 [Issues](../../issues) 是否已有类似问题
3. 提交新 Issue，详细描述问题

---

再次感谢你的贡献！ 🎉