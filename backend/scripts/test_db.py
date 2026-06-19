#!/usr/bin/env python3
"""简化的数据库迁移测试脚本"""

import sqlite3
from pathlib import Path

# 数据库路径
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "exam_review.db"

print(f"数据库路径: {DB_PATH}")
print(f"数据库是否存在: {DB_PATH.exists()}")

if DB_PATH.exists():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # 检查现有表
    print("\n现有表:")
    tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    for table in tables:
        print(f"  - {table['name']}")

    # 检查 knowledge_items 表结构
    if any(table['name'] == 'knowledge_items' for table in tables):
        print("\nknowledge_items 表结构:")
        columns = conn.execute("PRAGMA table_info(knowledge_items)").fetchall()
        for col in columns:
            print(f"  - {col['name']}: {col['type']}")

    conn.close()
    print("\n✓ 测试完成")
else:
    print("✗ 数据库文件不存在")