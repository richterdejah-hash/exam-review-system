# MySQL 运行与迁移方案

当前系统运行时已经默认使用 MySQL。SQLite 只作为历史数据来源，用于把 `backend/data/exam_review.db` 中的旧数据导出为 MySQL 可执行 SQL。

## 1. 默认连接配置

本地开发默认连接：

```env
DATABASE_URL=mysql://root:root@127.0.0.1:3306/exam_review?charset=utf8mb4
```

Docker 内部默认连接：

```env
DATABASE_URL=mysql://root:root@mysql:3306/exam_review?charset=utf8mb4
```

`docker-compose.yml` 已内置 `mysql` 服务，默认数据库为 `exam_review`，账号密码为 `root/root`。该配置只用于本地开发，不建议直接用于生产环境。

## 2. Schema 边界

MySQL 建表语句集中在 `backend/app/mysql_schema.py`，后端启动时由 `backend/app/database.py` 初始化。Schema 已按 MySQL 原生类型整理：

1. 索引、唯一键字段使用 `VARCHAR` 或 `CHAR`。
2. 长正文、AI 结果、JSON 字符串使用 `TEXT` 或 `MEDIUMTEXT`。
3. 表默认字符集为 `utf8mb4`，排序规则为 `utf8mb4_unicode_ci`。
4. 运行时数据库接口兼容现有 `conn.execute(...).fetchone()`、`lastrowid` 和 `?` 占位符写法，REST API 契约不变。

已覆盖数据：

1. 用户、会话、备考档案
2. 岗位与公告提醒
3. 行测记录、错题、申论答案
4. 素材、热点、模考、面试、专业科目
5. 学习计划、学习复盘、知识库、AI 调用日志

## 3. 导出旧 SQLite 数据

在项目根目录执行：

```bash
python backend/scripts/sqlite_to_mysql_dump.py --sqlite backend/data/exam_review.db --output output/mysql/exam_review_mysql_dump.sql --drop
```

参数说明：

```text
--sqlite   旧 SQLite 数据库路径
--output   输出的 MySQL SQL 文件路径
--drop     生成 DROP TABLE IF EXISTS，适合导入测试库
```

## 4. 导入 MySQL

先确保 MySQL 服务已启动：

```bash
docker compose up -d mysql
```

导入 dump：

```bash
mysql -u root -proot exam_review < output/mysql/exam_review_mysql_dump.sql
```

如果使用 Docker 容器内的 MySQL，也可以进入容器后导入，或把 SQL 文件挂载到容器再执行 `mysql` 命令。

## 5. 验证方式

1. 运行 `python backend/tests/smoke_test.py`，覆盖登录、岗位、公告、训练、申论、素材、模考、面试、AI 教练、导出。
2. 运行 `cd frontend && npm test`，确认登录页、驾驶舱和导航可渲染。
3. 运行 `cd frontend && npm run build`，确认 Vite 构建通过。
4. 访问 `http://127.0.0.1:5173`，使用 `admin@example.com / admin123456` 登录检查首页任务流和 AI 教练入口。

## 6. 注意事项

1. 导出的 SQL 可能包含学习记录和 AI 日志摘要，迁移文件不要公开。
2. 真实 DeepSeek API Key 不在数据库中，迁移不会导出密钥。
3. 多用户数据通过 `user_id` 隔离，导入后不要手工改乱用户 ID。
4. 如果 MySQL 已有旧数据，先备份再使用 `--drop` 导入。
5. 生产环境必须更换 MySQL 密码，并把 `DATABASE_URL` 写入服务器环境变量。
