#!/usr/bin/env python3
"""数据库迁移脚本 - 扩展知识库功能

本脚本用于:
1. 扩展 knowledge_items 表,添加层级关系字段
2. 创建知识点关系表 knowledge_relations
3. 创建知识点标签表 knowledge_tags 和 knowledge_item_tags
4. 创建知识点与题目关联表 knowledge_question_links
5. 创建必要的索引

Usage:
    python backend/scripts/migrate_knowledge_db.py [--dry-run]
"""

from __future__ import annotations

import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path

# Add backend app to path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.database import get_connection, now_text

# 数据库版本记录表
MIGRATION_VERSION_TABLE = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    version TEXT NOT NULL UNIQUE,
    description TEXT,
    applied_at TEXT NOT NULL
);
"""

# 扩展 knowledge_items 表的字段
KNOWLEDGE_ITEMS_EXTENSIONS = [
    ("parent_id", "INTEGER REFERENCES knowledge_items(id)"),
    ("level", "INTEGER DEFAULT 0"),
    ("path", "TEXT"),
    ("related_ids", "TEXT"),
    ("question_count", "INTEGER DEFAULT 0"),
    ("difficulty", "TEXT CHECK(difficulty IN ('简单', '中等', '困难'))"),
    ("exam_frequency", "TEXT CHECK(exam_frequency IN ('高频', '中频', '低频'))"),
    ("ai_summary", "TEXT"),
    ("source_type", "TEXT DEFAULT 'markdown'"),
]

# 知识点关系表
KNOWLEDGE_RELATIONS_TABLE = """
CREATE TABLE IF NOT EXISTS knowledge_relations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL REFERENCES knowledge_items(id) ON DELETE CASCADE,
    target_id INTEGER NOT NULL REFERENCES knowledge_items(id) ON DELETE CASCADE,
    relation_type TEXT NOT NULL DEFAULT 'related',
    weight REAL DEFAULT 1.0,
    description TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(source_id, target_id, relation_type)
);
"""

# 知识点标签表
KNOWLEDGE_TAGS_TABLE = """
CREATE TABLE IF NOT EXISTS knowledge_tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    category TEXT,
    usage_count INTEGER DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""

# 知识点与标签关联表
KNOWLEDGE_ITEM_TAGS_TABLE = """
CREATE TABLE IF NOT EXISTS knowledge_item_tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL REFERENCES knowledge_items(id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES knowledge_tags(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(item_id, tag_id)
);
"""

# 知识点与题目关联表
KNOWLEDGE_QUESTION_LINKS_TABLE = """
CREATE TABLE IF NOT EXISTS knowledge_question_links (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    knowledge_id INTEGER NOT NULL REFERENCES knowledge_items(id) ON DELETE CASCADE,
    question_type TEXT NOT NULL,
    question_id INTEGER NOT NULL,
    relevance_score REAL DEFAULT 1.0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(knowledge_id, question_type, question_id)
);
"""

# 需要创建的索引
INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_knowledge_parent ON knowledge_items(parent_id)",
    "CREATE INDEX IF NOT EXISTS idx_knowledge_level ON knowledge_items(level)",
    "CREATE INDEX IF NOT EXISTS idx_knowledge_path ON knowledge_items(path)",
    "CREATE INDEX IF NOT EXISTS idx_knowledge_category_module ON knowledge_items(category, module)",
    "CREATE INDEX IF NOT EXISTS idx_knowledge_difficulty ON knowledge_items(difficulty)",
    "CREATE INDEX IF NOT EXISTS idx_knowledge_frequency ON knowledge_items(exam_frequency)",
    "CREATE INDEX IF NOT EXISTS idx_knowledge_relations_source ON knowledge_relations(source_id)",
    "CREATE INDEX IF NOT EXISTS idx_knowledge_relations_target ON knowledge_relations(target_id)",
    "CREATE INDEX IF NOT EXISTS idx_knowledge_relations_type ON knowledge_relations(relation_type)",
    "CREATE INDEX IF NOT EXISTS idx_knowledge_tags_name ON knowledge_tags(name)",
    "CREATE INDEX IF NOT EXISTS idx_knowledge_tags_category ON knowledge_tags(category)",
    "CREATE INDEX IF NOT EXISTS idx_knowledge_item_tags_item ON knowledge_item_tags(item_id)",
    "CREATE INDEX IF NOT EXISTS idx_knowledge_item_tags_tag ON knowledge_item_tags(tag_id)",
    "CREATE INDEX IF NOT EXISTS idx_knowledge_question_links_knowledge ON knowledge_question_links(knowledge_id)",
    "CREATE INDEX IF NOT EXISTS idx_knowledge_question_links_question ON knowledge_question_links(question_type, question_id)",
]


def backup_database(db_path: Path) -> Path:
    """备份数据库文件"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = db_path.parent / f"{db_path.stem}_backup_{timestamp}.db"
    shutil.copy2(db_path, backup_path)
    print(f"✓ 数据库已备份到: {backup_path}")
    return backup_path


def has_column(conn, table_name: str, column_name: str) -> bool:
    """检查表是否已有某列"""
    columns = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    return any(column["name"] == column_name for column in columns)


def has_table(conn, table_name: str) -> bool:
    """检查表是否存在"""
    result = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (table_name,)
    ).fetchone()
    return result is not None


def get_migration_version(conn) -> str | None:
    """获取当前迁移版本"""
    if not has_table(conn, "schema_migrations"):
        return None
    result = conn.execute(
        "SELECT version FROM schema_migrations ORDER BY applied_at DESC LIMIT 1"
    ).fetchone()
    return result["version"] if result else None


def record_migration(conn, version: str, description: str):
    """记录迁移版本"""
    current = now_text()
    conn.execute(
        "INSERT INTO schema_migrations (version, description, applied_at) VALUES (?, ?, ?)",
        (version, description, current)
    )


def migrate_database(dry_run: bool = False) -> bool:
    """执行数据库迁移"""
    from app.database import DB_PATH

    print(f"\n{'='*60}")
    print(f"数据库迁移脚本")
    print(f"{'='*60}")
    print(f"数据库路径: {DB_PATH}")
    print(f"Dry-run 模式: {dry_run}")
    print(f"{'='*60}\n")

    if not DB_PATH.exists():
        print("✗ 数据库文件不存在,请先运行主程序初始化数据库")
        return False

    # 备份数据库
    if not dry_run:
        backup_path = backup_database(DB_PATH)
    else:
        print("[DRY-RUN] 会备份数据库")

    with get_connection() as conn:
        cursor = conn.cursor()

        try:
            # 1. 创建迁移版本表
            print("\n[Step 1/5] 创建迁移版本表...")
            if not dry_run:
                cursor.execute(MIGRATION_VERSION_TABLE)
                print("  ✓ schema_migrations 表已创建/存在")
            else:
                print("  [DRY-RUN] 会创建 schema_migrations 表")

            # 检查当前版本
            current_version = get_migration_version(conn)
            if current_version:
                print(f"  当前迁移版本: {current_version}")
            else:
                print("  这是首次迁移")

            # 2. 扩展 knowledge_items 表
            print("\n[Step 2/5] 扩展 knowledge_items 表...")
            added_columns = 0
            for column_name, column_def in KNOWLEDGE_ITEMS_EXTENSIONS:
                if not has_column(conn, "knowledge_items", column_name):
                    if not dry_run:
                        cursor.execute(f"ALTER TABLE knowledge_items ADD COLUMN {column_name} {column_def}")
                        print(f"  ✓ 添加字段: {column_name}")
                        added_columns += 1
                    else:
                        print(f"  [DRY-RUN] 会添加字段: {column_name}")
                else:
                    print(f"  - 字段已存在: {column_name}")

            if added_columns == 0 and not dry_run:
                print("  所有字段都已存在,无需扩展")

            # 3. 创建新表
            print("\n[Step 3/5] 创建新表...")
            new_tables = [
                ("knowledge_relations", KNOWLEDGE_RELATIONS_TABLE),
                ("knowledge_tags", KNOWLEDGE_TAGS_TABLE),
                ("knowledge_item_tags", KNOWLEDGE_ITEM_TAGS_TABLE),
                ("knowledge_question_links", KNOWLEDGE_QUESTION_LINKS_TABLE),
            ]

            for table_name, table_sql in new_tables:
                if not has_table(conn, table_name):
                    if not dry_run:
                        cursor.execute(table_sql)
                        print(f"  ✓ 创建表: {table_name}")
                    else:
                        print(f"  [DRY-RUN] 会创建表: {table_name}")
                else:
                    print(f"  - 表已存在: {table_name}")

            # 4. 创建索引
            print("\n[Step 4/5] 创建索引...")
            if not dry_run:
                for index_sql in INDEXES:
                    cursor.execute(index_sql)
                print(f"  ✓ 创建了 {len(INDEXES)} 个索引")
            else:
                print(f"  [DRY-RUN] 会创建 {len(INDEXES)} 个索引")

            # 5. 记录迁移版本
            print("\n[Step 5/5] 记录迁移版本...")
            migration_version = "20260616_knowledge_enhancement"
            migration_desc = "扩展知识库功能:添加层级关系、标签系统、题目关联"

            if not dry_run:
                record_migration(conn, migration_version, migration_desc)
                print(f"  ✓ 迁移版本已记录: {migration_version}")
            else:
                print(f"  [DRY-RUN] 会记录迁移版本: {migration_version}")

            # 提交事务
            if not dry_run:
                conn.commit()
                print("\n" + "="*60)
                print("✓ 数据库迁移成功!")
                print("="*60)
            else:
                print("\n" + "="*60)
                print("[DRY-RUN] 这是预览模式,未实际修改数据库")
                print("请去掉 --dry-run 参数执行实际迁移")
                print("="*60)

            return True

        except Exception as e:
            conn.rollback()
            print(f"\n✗ 数据库迁移失败: {e}")
            print("已回滚所有更改")
            if not dry_run:
                print(f"可以从备份恢复: {backup_path}")
            return False


def verify_migration() -> bool:
    """验证迁移是否成功"""
    print("\n" + "="*60)
    print("验证数据库迁移")
    print("="*60)

    with get_connection() as conn:
        # 检查 knowledge_items 表的新字段
        print("\n[检查] knowledge_items 表字段:")
        expected_columns = ["parent_id", "level", "path", "related_ids", "question_count",
                          "difficulty", "exam_frequency", "ai_summary", "source_type"]
        for col in expected_columns:
            if has_column(conn, "knowledge_items", col):
                print(f"  ✓ {col}")
            else:
                print(f"  ✗ {col} 缺失")
                return False

        # 检查新表
        print("\n[检查] 新表:")
        expected_tables = ["knowledge_relations", "knowledge_tags", "knowledge_item_tags", "knowledge_question_links"]
        for table in expected_tables:
            if has_table(conn, table):
                print(f"  ✓ {table}")
            else:
                print(f"  ✗ {table} 缺失")
                return False

        # 检查索引
        print("\n[检查] 索引:")
        indexes = conn.execute("SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_knowledge%'").fetchall()
        print(f"  ✓ 找到 {len(indexes)} 个知识库索引")

        print("\n" + "="*60)
        print("✓ 验证通过!")
        print("="*60)
        return True


def main():
    parser = argparse.ArgumentParser(description="数据库迁移脚本")
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='预览模式,不实际修改数据库'
    )
    parser.add_argument(
        '--verify',
        action='store_true',
        help='验证迁移结果'
    )
    args = parser.parse_args()

    if args.verify:
        verify_migration()
    else:
        migrate_database(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
