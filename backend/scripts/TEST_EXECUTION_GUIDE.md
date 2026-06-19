# 知识库导入测试流程执行手册

## 📋 测试概览

本文档提供完整的知识库导入测试流程,包括:
1. **环境检查** - Python、数据库、文件
2. **数据库迁移** - 创建知识库相关表
3. **解析Markdown** - 运行parse_mindmap_markdown.py
4. **导入数据库** - 运行import_knowledge_to_db.py
5. **验证结果** - 数据质量和统计

---

## ⚠️ 当前状态检查结果

### ✅ 已就绪
- **数据库文件**: `考公复习系统/backend/data/exam_review.db` (124KB)
- **源数据文件**: `output/all_mindmaps.md` (147KB)
- **sqlite3工具**: 可用 (版本 3.45.3)
- **解析脚本**: `parse_mindmap_markdown.py` 已存在
- **导入脚本**: `import_knowledge_to_db.py` 已存在

### ❌ 需要处理
- **knowledge_items表**: **不存在** (需要执行迁移)
- **knowledge_tags表**: **不存在** (需要执行迁移)
- **knowledge_item_tags表**: **不存在** (需要执行迁移)
- **Python环境**: Windows Store版本可能有问题

---

## 🚀 执行步骤

### Step 1: 数据库迁移 (创建知识库表)

**方式A: 使用Alembic (推荐)**

```bash
cd 考公复习系统/backend

# 1. 检查迁移文件
ls migrations/versions/

# 2. 生成迁移(如果不存在)
alembic revision --autogenerate -m "add_knowledge_tables"

# 3. 执行迁移
alembic upgrade head

# 4. 验证表结构
sqlite3 data/exam_review.db ".tables"
sqlite3 data/exam_review.db "PRAGMA table_info(knowledge_items);"
```

**方式B: 手动创建表 (快速方案)**

```bash
sqlite3 考公复习系统/backend/data/exam_review.db << 'EOF'

-- 知识点主表
CREATE TABLE IF NOT EXISTS knowledge_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    module TEXT,
    content TEXT NOT NULL,
    source_path TEXT,
    content_type TEXT DEFAULT 'markdown',
    tags TEXT,  -- JSON数组格式
    content_hash TEXT UNIQUE,
    parent_id INTEGER,
    level INTEGER DEFAULT 0,
    source_type TEXT DEFAULT 'manual',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (parent_id) REFERENCES knowledge_items(id)
);

-- 标签表
CREATE TABLE IF NOT EXISTS knowledge_tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    category TEXT,
    usage_count INTEGER DEFAULT 0,
    created_at TEXT NOT NULL
);

-- 知识点-标签关联表
CREATE TABLE IF NOT EXISTS knowledge_item_tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL,
    tag_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (item_id) REFERENCES knowledge_items(id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES knowledge_tags(id) ON DELETE CASCADE,
    UNIQUE(item_id, tag_id)
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_knowledge_category ON knowledge_items(category);
CREATE INDEX IF NOT EXISTS idx_knowledge_module ON knowledge_items(module);
CREATE INDEX IF NOT EXISTS idx_knowledge_parent ON knowledge_items(parent_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_source ON knowledge_items(source_path);
CREATE INDEX IF NOT EXISTS idx_tag_name ON knowledge_tags(name);
CREATE INDEX IF NOT EXISTS idx_tag_usage ON knowledge_tags(usage_count);

EOF
```

**验证命令:**
```bash
sqlite3 考公复习系统/backend/data/exam_review.db ".tables knowledge_%"
sqlite3 考公复习系统/backend/data/exam_review.db "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'knowledge%';"
```

---

### Step 2: 解析Markdown文件

**命令:**
```bash
cd 考公复习系统/backend

# 使用完整Python路径(避免Windows Store问题)
python scripts/parse_mindmap_markdown.py \
  --input ../../output/all_mindmaps.md \
  --output ../../output/knowledge_items.json \
  --stats

# 或者直接指定Python解释器
/c/Users/17159/AppData/Local/Microsoft/WindowsApps/python.exe \
  scripts/parse_mindmap_markdown.py \
  --input ../../output/all_mindmaps.md \
  --output ../../output/knowledge_items.json
```

**预期输出:**
```
开始解析: ../../output/all_mindmaps.md
============================================================
找到 X 个主题章节

解析章节: [章节名称]
...

解析完成,共提取 X 个知识点
============================================================

✓ 已导出JSON文件: ../../output/knowledge_items.json
  文件大小: X KB

解析统计报告
============================================================
[总览]
  知识点总数: X
  章节(主题)数: X
  标签总数: X

[分类分布]
  行测/判断推理: X 条
  行测/言语理解: X 条
  ...
```

**验证:**
```bash
# 检查生成的JSON文件
ls -lh output/knowledge_items.json

# 查看JSON文件前几行
head -50 output/knowledge_items.json

# 统计知识点数量
python -c "import json; data=json.load(open('output/knowledge_items.json')); print(f'共{len(data)}条知识点')"
```

---

### Step 3: 导入数据库

**命令:**
```bash
cd 考公复习系统/backend

python scripts/import_knowledge_to_db.py \
  --input ../../output/knowledge_items.json \
  --batch-size 100
```

**预期输出:**
```
开始导入知识点数据
============================================================
输入文件: ../../output/knowledge_items.json
待导入知识点数: X
批处理大小: 100
============================================================
已加载 0 个现有标签

  进度: X/X (导入:X 跳过:0 错误:0)

导入统计报告
============================================================
[总览]
  导入成功: X 条
  跳过(已存在): 0 条
  导入失败: 0 条

[分类统计]
  行测: X 条
  申论: X 条
  ...

[标签统计]
  标签总数: X 个
  [热门标签] (前10)
    逻辑: X 次
    推理: X 次
    ...

============================================================
✓ 导入完成!
============================================================
```

---

### Step 4: 验证导入结果

**命令集:**
```bash
# 1. 总体统计
sqlite3 考公复习系统/backend/data/exam_review.db << 'EOF'
SELECT '知识点总数' as metric, COUNT(*) as value FROM knowledge_items;
SELECT '标签总数' as metric, COUNT(*) as value FROM knowledge_tags;
SELECT '关联总数' as metric, COUNT(*) as value FROM knowledge_item_tags;
EOF

# 2. 分类分布
sqlite3 考公复习系统/backend/data/exam_review.db << 'EOF'
SELECT category, COUNT(*) as count
FROM knowledge_items
GROUP BY category
ORDER BY count DESC;
EOF

# 3. 模块分布
sqlite3 考公复习系统/backend/data/exam_review.db << 'EOF'
SELECT category, module, COUNT(*) as count
FROM knowledge_items
WHERE module IS NOT NULL
GROUP BY category, module
ORDER BY count DESC
LIMIT 10;
EOF

# 4. 层级分布
sqlite3 考公复习系统/backend/data/exam_review.db << 'EOF'
SELECT level, COUNT(*) as count
FROM knowledge_items
GROUP BY level
ORDER BY level;
EOF

# 5. 热门标签
sqlite3 考公复习系统/backend/data/exam_review.db << 'EOF'
SELECT name, usage_count
FROM knowledge_tags
ORDER BY usage_count DESC
LIMIT 10;
EOF

# 6. 随机抽取5条数据查看质量
sqlite3 考公复习系统/backend/data/exam_review.db << 'EOF'
SELECT id, title, category, module, level,
       SUBSTR(content, 1, 50) as content_preview
FROM knowledge_items
ORDER BY RANDOM()
LIMIT 5;
EOF

# 7. 检查父子关系完整性
sqlite3 考公复习系统/backend/data/exam_review.db << 'EOF'
SELECT
  COUNT(*) as total_items,
  COUNT(parent_id) as has_parent,
  COUNT(*) - COUNT(parent_id) as root_items
FROM knowledge_items;
EOF

# 8. 检查数据来源
sqlite3 考公复习系统/backend/data/exam_review.db << 'EOF'
SELECT source_type, COUNT(*) as count
FROM knowledge_items
GROUP BY source_type;
EOF
```

---

## 🔧 常见问题排查

### 问题1: Python命令失败

**症状:**
```
Error: Exit code 49
或
Python was not found; run without arguments to install from the Microsoft Store
```

**解决方案:**
```bash
# 方案A: 使用Anaconda/Miniconda
conda activate base  # 或你的环境名
python scripts/parse_mindmap_markdown.py ...

# 方案B: 安装正式版Python
# 下载: https://www.python.org/downloads/
# 安装时勾选 "Add Python to PATH"

# 方案C: 使用完整路径
/c/Users/17159/AppData/Local/Programs/Python/Python3X/python.exe ...
```

### 问题2: 数据库锁定

**症状:**
```
database is locked
```

**解决方案:**
```bash
# 检查是否有其他进程占用
lsof 考公复习系统/backend/data/exam_review.db  # Linux/Mac
# 或关闭所有数据库连接

# 增加超时时间
sqlite3 考公复习系统/backend/data/exam_review.db "PRAGMA busy_timeout = 5000;"
```

### 问题3: JSON文件编码错误

**症状:**
```
UnicodeDecodeError: 'utf-8' codec can't decode...
```

**解决方案:**
```bash
# 检查文件编码
file output/all_mindmaps.md

# 转换编码(如果是GBK)
iconv -f GBK -t UTF-8 output/all_mindmaps.md > output/all_mindmaps_utf8.md

# 或在脚本中指定编码
python -c "
import json
with open('output/knowledge_items.json', 'r', encoding='utf-8-sig') as f:
    data = json.load(f)
print(f'成功读取{len(data)}条')
"
```

### 问题4: 导入重复数据

**症状:**
```
跳过(已存在): X 条 (预期为0)
```

**解决方案:**
```bash
# 清空已有数据重新导入
sqlite3 考公复习系统/backend/data/exam_review.db << 'EOF'
DELETE FROM knowledge_item_tags;
DELETE FROM knowledge_tags;
DELETE FROM knowledge_items WHERE source_type = 'mindmap_ocr';
EOF

# 重新运行导入
python scripts/import_knowledge_to_db.py --input ../../output/knowledge_items.json
```

---

## 📊 预期数据质量指标

基于 `all_mindmaps.md` (147KB),预期结果:

| 指标 | 预期值 | 说明 |
|------|--------|------|
| 知识点总数 | 500-1500 | 根据解析算法不同 |
| 分类数 | 5-8 | 行测、申论、面试、法律、常识等 |
| 模块数 | 15-30 | 各分类下的细分模块 |
| 标签总数 | 100-300 | 从内容提取的标签 |
| 平均层级 | 2-4 | 知识树的深度 |
| 树形完整度 | >95% | 有parent_id的节点比例 |
| 分类准确度 | >85% | 人工抽查分类是否合理 |
| 标签相关度 | >80% | 标签与内容的相关性 |

---

## 🎯 下一步计划

完成导入后,可以继续:

1. **Phase 8**: 集成Chroma向量数据库,实现语义搜索
2. **Phase 9**: 扩展API接口(搜索、树形结构、关联查询)
3. **Phase 10**: AI功能增强(智能摘要、题目生成)
4. **Phase 11**: 前端界面开发(知识树可视化)
5. **Phase 12**: 系统测试与性能优化

---

## 📝 执行日志模板

建议记录执行过程:

```markdown
## 执行日志 - [日期]

### Step 1: 数据库迁移
- 执行时间: [时间]
- 执行命令: [命令]
- 结果: [成功/失败]
- 输出日志: [粘贴输出]

### Step 2: 解析Markdown
- 执行时间: [时间]
- 执行命令: [命令]
- 结果: [成功/失败]
- 输出日志: [粘贴输出]
- JSON文件大小: [KB]

### Step 3: 导入数据库
- 执行时间: [时间]
- 执行命令: [命令]
- 结果: [成功/失败]
- 导入数量: [数量]
- 错误数量: [数量]

### Step 4: 验证结果
- 各项统计: [粘贴统计结果]
- 数据质量评估: [人工检查结论]

### 问题记录
- [遇到的问题]
- [解决方法]
```

---

**执行建议**: 先执行 Step 1 创建表结构,然后按顺序执行 Step 2-4。遇到问题参考排查章节或查询文档。