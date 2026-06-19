# 部署说明

## 1. 本地开发

后端：

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

前端：

```bash
cd frontend
npm install
npm run dev
```

默认本地账号：

```text
admin@example.com / admin123456
```

正式自用前建议复制 `backend/.env.example` 为 `backend/.env`，修改 `DEFAULT_USER_EMAIL` 和 `DEFAULT_USER_PASSWORD`。

## 2. Docker Compose 部署

在项目根目录执行：

```bash
docker compose up -d --build
```

访问地址：

```text
前端：http://127.0.0.1:5173
后端：http://127.0.0.1:8000
接口文档：http://127.0.0.1:8000/docs
```

Docker 模式下前端通过 Nginx 将 `/api/` 代理到后端，构建参数为：

```text
VITE_API_BASE=/api/v1
```

## 3. 生产环境建议

1. 修改默认登录邮箱和密码。
2. 配置真实 `DEEPSEEK_API_KEY`，不配置时系统会使用本地规则兜底。
3. 将 `backend/data` 挂载到持久化目录。
4. 外网部署时使用 Nginx 或 Caddy 配置 HTTPS。
5. 不要把 `.env`、SQLite 数据库、备份 SQL 提交到仓库。

## 4. 常用维护命令

查看容器：

```bash
docker compose ps
```

查看后端日志：

```bash
docker compose logs -f backend
```

重新构建：

```bash
docker compose up -d --build
```

停止服务：

```bash
docker compose down
```
