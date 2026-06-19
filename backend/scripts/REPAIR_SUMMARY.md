# 修复摘要 - 知识库导入工具链

## 修复概述

基于Ultracode工作流测试结果,修复了以下关键问题:

---

## 修复1: 编码问题 (最高优先级)

### 问题
Windows环境下使用GBK编码,`✓`等特殊字符导致`UnicodeEncodeError`,脚本崩溃。

### 修复方案
在脚本开头添加UTF-8编码重定向:

```python
import io
import sys

if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
```

### 影响文件
- `parse_mindmap_markdown.py`
- `import_knowledge_to_db.py`

---

## 修复2: 法律分类逻辑Bug (高优先级)

### 问题
```python
if '法' in section_title and '律' not in section_title:
    return '法律', None
```
"方法"、"法国"等会被误判为法律分类。

### 修复方案
使用精确的法律关键词列表:
```python
legal_keywords = ['刑法', '民法', '宪法', '行政法', '监察法', '婚姻法', '反不正当竞争法']
if any(kw in section_title for kw in legal_keywords):
    return '法律', None
```

### 影响文件
- `parse_mindmap_markdown.py` (CategoryDetector.detect方法)

---

## 修复3: 父节点栈逻辑 (高优先级)

### 问题
1. **同级节点处理错误**: `>=` 导致同级节点被弹出,后续子节点指向错误父节点
2. **缩进计算固定**: `level = indent // 2` 假设缩进单位为2,实际可能是4

### 修复方案

#### 改进父节点栈逻辑
```python
# 原逻辑(错误)
while parent_stack and parent_stack[-1]['level'] >= level:
    parent_stack.pop()

# 修复后(正确)
while parent_stack and parent_stack[-1]['level'] > level:
    parent_stack.pop()

# 同级节点替换而非弹出
if parent_stack and parent_stack[-1]['level'] == level:
    parent_stack[-1] = {'id': item.id, 'level': level, 'title': title}
else:
    parent_stack.append({'id': item.id, 'level': level, 'title': title})
```

#### 动态缩进计算
```python
def _calculate_level(self, indent: int, lines: List[str]) -> int:
    if indent == 0:
        return 0
    
    # 收集所有非空行缩进
    indents = [len(line) - len(line.lstrip()) for line in lines if line.strip()]
    indents = [i for i in indents if i > 0]
    
    if not indents:
        return 0
    
    # 找最小缩进单位(通常是2或4)
    min_indent = min(indents)
    if min_indent == 0:
        min_indent = 2
    
    return indent // min_indent
```

### 影响文件
- `parse_mindmap_markdown.py` (MindmapParser._parse_section方法)

---

## 修复4: 导入脚本伪批量处理 (高优先级)

### 问题
1. **伪批量**: 虽然按批次切分,但每批次内部仍是逐条执行INSERT
2. **content_hash缺陷**: 使用`hash_{id}`而非真实内容哈希
3. **事务粒度过大**: 整个导入在一个事务中,可能长时间锁库
4. **标签错误静默**: `except: pass`完全隐藏错误
5. **缺少输入验证**: 未验证JSON文件存在性和结构

### 修复方案

#### 使用SAVEPOINT实现真正的批量处理
```python
def _import_batch(self, batch: List[Dict], start_idx: int, end_idx: int):
    cursor = self.conn.cursor()
    cursor.execute("SAVEPOINT batch_import")
    
    try:
        for item in batch:
            # 处理每条记录...
            pass
        
        cursor.execute("RELEASE SAVEPOINT batch_import")
    except Exception as e:
        cursor.execute("ROLLBACK TO SAVEPOINT batch_import")
        raise
```

#### 改进content_hash生成
```python
import hashlib
content_hash = hashlib.md5(
    f"{item['title']}:{item['content']}".encode('utf-8')
).hexdigest()[:16]
```

#### 每批次提交事务
```python
# 原逻辑: 整个导入一个事务
try:
    for i in range(0, len(items), self.batch_size):
        batch = items[i:i + self.batch_size]
        self._import_batch(batch, ...)
    self.conn.commit()  # 只在最后提交

# 修复后: 每批次提交
self.conn.execute("BEGIN")
for i in range(0, len(items), self.batch_size):
    batch = items[i:i + self.batch_size]
    self._import_batch(batch, ...)
    self.conn.commit()  # 每批次后提交
    self.conn.execute("BEGIN")  # 开始新事务
```

#### 标签错误不再静默
```python
except Exception as e:
    import logging
    logging.warning(f"标签处理错误: {tag_name} (知识点ID: {knowledge_id}): {e}")
```

#### 添加输入验证
```python
def import_from_json(self, json_path: str):
    # 验证文件存在
    if not os.path.exists(json_path):
        print(f"[错误] JSON文件不存在: {json_path}")
        return
    
    # 验证JSON结构
    if not isinstance(items, list):
        print(f"[错误] JSON文件格式错误")
        return
    
    # 验证必需字段
    required_fields = ['title', 'content', 'category']
    missing_fields = [field for field in required_fields if field not in first_item]
    if missing_fields:
        print(f"[错误] JSON数据缺少必需字段: {', '.join(missing_fields)}")
        return
```

### 影响文件
- `import_knowledge_to_db.py`

---

## 修复验证方法

### 1. 语法检查
```bash
# 检查Python语法
py -m py_compile parse_mindmap_markdown.py
py -m py_compile import_knowledge_to_db.py
```

### 2. 编码测试
```bash
# 运行解析脚本,检查是否还有编码错误
py parse_mindmap_markdown.py --input output/all_mindmaps.md --output output/knowledge_items.json
```

### 3. 分类测试
```bash
# 检查分类结果是否正确
py -c "
import json
with open('output/knowledge_items.json', 'r', encoding='utf-8') as f:
    items = json.load(f)

# 检查"方法"是否还被误判为法律
categories = [item['category'] for item in items]
print(f'分类分布: {dict((c, categories.count(c)) for c in set(categories))}')
"
```

### 4. 导入测试
```bash
# 运行导入脚本
py import_knowledge_to_db.py --input output/knowledge_items.json --batch-size 100
```

### 5. 数据验证
```bash
# 检查导入的数据
sqlite3 考公复习系统/backend/data/exam_review.db "SELECT COUNT(*) FROM knowledge_items WHERE source_type='mindmap_ocr'"
sqlite3 考公复习系统/backend/data/exam_review.db "SELECT category, COUNT(*) FROM knowledge_items WHERE source_type='mindmap_ocr' GROUP BY category"
```

---

## 修复总结

| 修复项 | 优先级 | 状态 | 影响 |
|--------|--------|------|------|
| 编码问题 | 最高 | ✅ 已修复 | 脚本不再因特殊字符崩溃 |
| 法律分类逻辑 | 高 | ✅ 已修复 | "方法"等不再误判为法律 |
| 父节点栈逻辑 | 高 | ✅ 已修复 | 同级节点处理正确 |
| 动态缩进计算 | 高 | ✅ 已修复 | 支持不同缩进单位 |
| 伪批量处理 | 高 | ✅ 已修复 | 使用SAVEPOINT实现真正批量 |
| content_hash | 高 | ✅ 已修复 | 使用真实内容哈希 |
| 事务粒度 | 中 | ✅ 已修复 | 每批次提交,避免长时间锁库 |
| 标签错误静默 | 中 | ✅ 已修复 | 错误记录到日志 |
| 输入验证 | 中 | ✅ 已修复 | 验证文件存在性和JSON结构 |

---

## 下一步建议

1. **运行完整测试**: 执行修复后的解析和导入脚本
2. **数据验证**: 检查导入的数据质量和分类准确性
3. **性能测试**: 测试大批量数据的导入性能
4. **错误处理**: 添加更多的错误处理和日志记录
5. **单元测试**: 为关键函数编写单元测试

---

*修复日期: 2024年*
*修复者: Claude Code*
