# 公考复习系统 - 知识库完善工具集

本文档说明如何使用提供的脚本工具来完善公考复习系统的知识库功能。

## 📁 文件结构

```
考公复习系统/backend/
├── scripts/
│   ├── migrate_knowledge_db.py     # 数据库迁移脚本(Python)
│   ├── migrate_knowledge.sql        # SQL迁移文件
│   ├── migrate_database.bat         # Windows批处理迁移脚本
│   ├── parse_mindmap_markdown.py    # 知识点解析脚本
│   └── README_KNOWLEDGE_IMPORT.md   # 本文档
├── data/
│   └── exam_review.db               # SQLite数据库
└── app/
    └── database.py                  # 数据库核心代码

output/
└── all_mindmaps.md                  # OCR提取的知识点数据源
```

## 🚀 快速开始

### 步骤1: 数据库迁移

#### 方法A: 使用Python脚本(推荐)

```bash
# 1. 预览迁移(dry-run模式)
cd 考公复习系统/backend
python scripts/migrate_knowledge_db.py --dry-run

# 2. 执行实际迁移
python scripts/migrate_knowledge_db.py

# 3. 验证迁移结果
python scripts/migrate_knowledge_db.py --verify
```

#### 方法B: 使用SQL文件

```bash
# 1. 备份数据库
sqlite3 data/exam_review.db ".backup data/exam_review_backup.db"

# 2. 执行SQL迁移
sqlite3 data/exam_review.db < scripts/migrate_knowledge.sql
```

#### 方法C: 使用Windows批处理

```cmd
cd 考公复习系统\backend\scripts
migrate_database.bat
```

### 步骤2: 解析知识点数据

```bash
# 解析all_mindmaps.md并生成JSON
cd 考公复习系统/backend
python scripts/parse_mindmap_markdown.py \
  --input ../../../output/all_mindmaps.md \
  --output ../../../output/knowledge_items.json \
  --stats
```

**输出示例:**
```
开始解析: output/all_mindmaps.md
============================================================
找到 50 个主题章节

解析章节: 世界地理
解析章节: 中医常识
...

解析完成,共提取 6500 个知识点
============================================================

[总览]
  知识点总数: 6500
  章节(主题)数: 50
  标签总数: 850

[分类分布]
  行测/判断推理: 1200 条
  法律/刑法: 950 条
  常识/历史与文化: 800 条
  ...
```

### 步骤3: 导入数据库

创建导入脚本 `import_knowledge_to_db.py`:

```python
#!/usr/bin/env python3
"""将解析好的知识点JSON导入数据库"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.database import get_connection, encode_json, now_text

def import_from_json(json_path: str):
    """从JSON文件导入知识点到数据库"""
    with open(json_path, 'r', encoding='utf-8') as f:
        items = json.load(f)

    print(f"开始导入 {len(items)} 个知识点...")

    conn = get_connection()
    cursor = conn.cursor()

    imported = 0
    skipped = 0

    for item in items:
        try:
            # 检查是否已存在(基于标题和section_title)
            existing = cursor.execute(
                "SELECT id FROM knowledge_items WHERE title = ? AND source_path = ?",
                (item['title'], f"mindmap/{item['section_title']}")
            ).fetchone()

            if existing:
                skipped += 1
                continue

            # 插入新记录
            current = now_text()
            cursor.execute("""
                INSERT INTO knowledge_items (
                    title, category, module, content, source_path,
                    content_type, tags, content_hash, parent_id, level,
                    source_type, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                item['title'],
                item['category'],
                item['module'],
                item['content'],
                f"mindmap/{item['section_title']}",
                'markdown',
                encode_json(item['tags']),
                f"hash_{item['id']}",  # 简化hash
                item['parent_id'],
                item['level'],
                'mindmap_ocr',
                current,
                current
            ))
            imported += 1

            if imported % 100 == 0:
                print(f"  已导入 {imported} 条...")

        except Exception as e:
            print(f"  [错误] 导入失败: {item['title']} - {e}")

    conn.commit()
    conn.close()

    print(f"\n导入完成:")
    print(f"  成功: {imported} 条")
    print(f"  跳过: {skipped} 条")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', default='output/knowledge_items.json')
    args = parser.parse_args()
    import_from_json(args.input)
```

运行导入:
```bash
python scripts/import_knowledge_to_db.py --input ../../../output/knowledge_items.json
```

## 📊 数据结构说明

### knowledge_items 表字段

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | INTEGER | 主键 |
| title | TEXT | 知识点标题 |
| category | TEXT | 分类(行测/申论/面试/法律/常识) |
| module | TEXT | 模块(如:判断推理/刑法/历史与文化) |
| content | TEXT | 知识点内容 |
| source_path | TEXT | 来源路径(如: mindmap/世界地理) |
| parent_id | INTEGER | 父知识点ID |
| level | INTEGER | 层级(0=顶级, 1=一级子节点...) |
| tags | TEXT | 标签(JSON数组) |
| difficulty | TEXT | 难度(简单/中等/困难) |
| exam_frequency | TEXT | 考试频率(高频/中频/低频) |
| ai_summary | TEXT | AI生成的摘要 |
| source_type | TEXT | 来源类型(markdown/attachment/mindmap_ocr) |

### 新建的关系表

#### knowledge_relations (知识点关系表)
- `source_id`: 源知识点ID
- `target_id`: 目标知识点ID
- `relation_type`: 关系类型(related/parent_child/prerequisite/contrast)
- `weight`: 关系权重

#### knowledge_tags (标签表)
- `name`: 标签名称
- `category`: 标签所属分类
- `usage_count`: 使用次数

#### knowledge_item_tags (知识点-标签关联表)
- `item_id`: 知识点ID
- `tag_id`: 标签ID

#### knowledge_question_links (知识点-题目关联表)
- `knowledge_id`: 知识点ID
- `question_type`: 题目类型(xingce/shenlun/interview/professional)
- `question_id`: 题目ID
- `relevance_score`: 相关度分数

## 🎯 智能分类规则

解析器使用以下规则进行智能分类:

1. **优先级1 - 主题标题匹配**: 从##标题(如"世界地理.png")中匹配关键词
2. **优先级2 - 知识点标题匹配**: 从知识点标题中匹配关键词
3. **优先级3 - 内容匹配**: 从知识点内容中匹配关键词
4. **默认分类**: 无法匹配的归类为"其他"

### 分类关键词示例

```python
CATEGORY_KEYWORDS = {
    '行测': {
        '判断推理': ['图形推理', '定义判断', '类比推理', '逻辑判断'],
        '言语理解与表达': ['语句表达', '逻辑填空', '阅读理解'],
        '数量关系': ['方程法', '工程问题', '行程问题', '排列组合'],
        '资料分析': ['基期量', '现期量', '增长率', '比重'],
    },
    '法律': {
        '刑法': ['犯罪', '刑罚', '罪名', '刑事责任'],
        '民法': ['民事', '合同', '侵权', '物权'],
        '宪法': ['公民权利', '国家机构'],
        '行政法': ['行政许可', '行政处罚', '行政复议'],
    },
    # ... 更多分类
}
```

## 📝 标签提取规则

1. **提取【】中的内容**: 如`【乌拉尔山/高加索山脉】` → `["乌拉尔山", "高加索山脉"]`
2. **匹配常用标签库**: 根据分类匹配预定义标签
3. **添加模块标签**: 将模块名作为标签
4. **提取高频词**: 提取内容中出现2次以上的2-4字中文词

## ⚠️ 注意事项

1. **数据备份**: 执行迁移前务必备份数据库
2. **Python环境**: 需要Python 3.8+和标准库
3. **编码格式**: 所有文件使用UTF-8编码
4. **路径问题**: Windows路径使用正斜杠或双反斜杠
5. **幂等性**: 导入脚本支持重复运行,会跳过已存在的知识点

## 🔧 故障排除

### 问题1: Python模块导入失败

```bash
# 检查Python版本
python --version

# 添加backend到Python路径
export PYTHONPATH="${PYTHONPATH}:/path/to/backend"
```

### 问题2: 数据库锁定错误

```bash
# 确保没有其他程序打开数据库
# 或使用WAL模式
sqlite3 data/exam_review.db "PRAGMA journal_mode=WAL;"
```

### 问题3: 编码错误

```bash
# 确保文件是UTF-8编码
file output/all_mindmaps.md
# 输出应为: UTF-8 Unicode text
```

## 📈 性能优化

### 大批量导入

如果知识点数量超过10000条,建议:

1. 使用批量插入(每100条提交一次)
2. 临时关闭索引:
   ```sql
   PRAGMA synchronous = OFF;
   PRAGMA cache_size = 10000;
   ```
3. 导入完成后重建索引

### 查询优化

常用查询已建立索引:
- `idx_knowledge_category_module`: 分类+模块查询
- `idx_knowledge_parent`: 父子关系查询
- `idx_knowledge_level`: 层级查询

## 🎓 下一步

完成知识库导入后,可以进行:

1. **API扩展**: 添加知识点搜索、树形结构、关联查询等API
2. **向量搜索**: 集成Chroma向量数据库实现语义搜索
3. **AI功能**: 使用DeepSeek生成知识点摘要和练习题
4. **前端开发**: 实现知识树浏览、搜索、详情页等界面

详见实施计划文档: `C:\Users\17159\.claude\plans\hidden-humming-castle.md`
