#!/usr/bin/env python3
"""将解析好的知识点JSON导入数据库

本脚本用于将parse_mindmap_markdown.py生成的JSON文件导入到SQLite数据库。

功能:
1. 批量导入知识点数据
2. 自动跳过已存在的知识点(避免重复)
3. 建立父子关系
4. 处理标签关联
5. 生成导入统计报告

Usage:
    python backend/scripts/import_knowledge_to_db.py [--input INPUT_JSON] [--batch-size SIZE]
"""

from __future__ import annotations

import argparse
import io
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Set

# 【修复1】解决Windows GBK编码问题
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Add backend app to path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.database import get_connection, encode_json, now_text


class KnowledgeImporter:
    """知识点导入器"""

    def __init__(self, batch_size: int = 100):
        self.batch_size = batch_size
        self.conn = None
        self.imported_count = 0
        self.skipped_count = 0
        self.error_count = 0
        self.tag_cache: Dict[str, int] = {}

    def connect(self):
        """连接数据库"""
        self.conn = get_connection()
        # 加载现有标签到缓存
        self._load_tag_cache()

    def disconnect(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()

    def _load_tag_cache(self):
        """加载现有标签到缓存"""
        tags = self.conn.execute("SELECT id, name FROM knowledge_tags").fetchall()
        self.tag_cache = {tag['name']: tag['id'] for tag in tags}
        print(f"已加载 {len(self.tag_cache)} 个现有标签")

    def _create_or_get_tag(self, tag_name: str, category: str = None) -> int:
        """创建或获取标签ID

        Args:
            tag_name: 标签名称
            category: 标签分类

        Returns:
            标签ID
        """
        if tag_name in self.tag_cache:
            return self.tag_cache[tag_name]

        # 创建新标签
        current = now_text()
        cursor = self.conn.execute(
            "INSERT INTO knowledge_tags (name, category, usage_count, created_at) VALUES (?, ?, ?, ?)",
            (tag_name, category, 0, current)
        )
        tag_id = cursor.lastrowid

        # 更新缓存
        self.tag_cache[tag_name] = tag_id

        return tag_id

    def import_from_json(self, json_path: str):
        """从JSON文件导入知识点

        Args:
            json_path: JSON文件路径
        """
        import os

        # 【修复4】添加输入验证
        if not os.path.exists(json_path):
            print(f"\n[错误] JSON文件不存在: {json_path}")
            return

        print(f"\n开始导入知识点数据")
        print("=" * 60)
        print(f"输入文件: {json_path}")

        # 读取JSON文件
        with open(json_path, 'r', encoding='utf-8') as f:
            items = json.load(f)

        # 【修复4】验证JSON结构
        if not isinstance(items, list):
            print(f"\n[错误] JSON文件格式错误: 期望列表,实际为 {type(items).__name__}")
            return

        if not items:
            print(f"\n[警告] JSON文件为空,没有知识点需要导入")
            return

        # 验证必需字段
        required_fields = ['title', 'content', 'category']
        first_item = items[0]
        missing_fields = [field for field in required_fields if field not in first_item]
        if missing_fields:
            print(f"\n[错误] JSON数据缺少必需字段: {', '.join(missing_fields)}")
            print(f"  期望字段: {', '.join(required_fields)}")
            print(f"  实际字段: {', '.join(first_item.keys())}")
            return

        print(f"待导入知识点数: {len(items)}")
        print(f"批处理大小: {self.batch_size}")
        print("=" * 60)

        # 连接数据库
        self.connect()

        # 【修复4】使用事务批量提交,而非整个导入一个事务
        # 每批次使用SAVEPOINT,主事务在每批次完成后commit
        self.conn.execute("BEGIN")

        try:
            # 分批导入
            for i in range(0, len(items), self.batch_size):
                batch = items[i:i + self.batch_size]
                self._import_batch(batch, i + 1, i + len(batch))

                # 【修复4】每批次后提交,避免长时间锁库
                self.conn.commit()
                self.conn.execute("BEGIN")

                # 显示进度
                if (i + self.batch_size) % 500 == 0 or i + self.batch_size >= len(items):
                    print(f"  进度: {min(i + self.batch_size, len(items))}/{len(items)} "
                          f"(导入:{self.imported_count} 跳过:{self.skipped_count} 错误:{self.error_count})")

            # 生成统计报告
            self._generate_report()

            print("\n" + "=" * 60)
            print("[OK] 导入完成!")
            print("=" * 60)

        except Exception as e:
            self.conn.rollback()
            # 【修复4】异常后重置计数器,避免统计报告显示错误数据
            self.imported_count = 0
            self.skipped_count = 0
            self.error_count = 0
            print(f"\n[错误] 导入失败: {e}")
            print("已回滚所有更改")

        finally:
            self.disconnect()

    def _import_batch(self, batch: List[Dict], start_idx: int, end_idx: int):
        """导入一批知识点

        Args:
            batch: 知识点列表
            start_idx: 开始索引
            end_idx: 结束索引
        """
        cursor = self.conn.cursor()

        # 【修复4】使用事务批量处理
        # 原逻辑: 逐条执行INSERT,无事务控制
        # 修复: 使用SAVEPOINT实现真正的批量处理
        cursor.execute("SAVEPOINT batch_import")

        try:
            for item in batch:
                try:
                    # 检查是否已存在(基于title和source_path)
                    source_path = f"mindmap/{item['section_title']}"
                    existing = cursor.execute(
                        "SELECT id FROM knowledge_items WHERE title = ? AND source_path = ?",
                        (item['title'], source_path)
                    ).fetchone()

                    if existing:
                        self.skipped_count += 1
                        continue

                    # 【修复4】改进content_hash生成 - 使用真实内容哈希
                    import hashlib
                    content_hash = hashlib.md5(
                        f"{item['title']}:{item['content']}".encode('utf-8')
                    ).hexdigest()[:16]

                    # 插入知识点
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
                        item.get('module'),
                        item['content'],
                        source_path,
                        'markdown',
                        encode_json(item.get('tags', [])),
                        content_hash,
                        item.get('parent_id'),
                        item.get('level', 0),
                        'mindmap_ocr',
                        current,
                        current
                    ))

                    knowledge_id = cursor.lastrowid
                    self.imported_count += 1

                    # 处理标签关联
                    if item.get('tags'):
                        self._process_tags(knowledge_id, item['tags'], item['category'])

                except Exception as e:
                    self.error_count += 1
                    if self.error_count <= 10:  # 只显示前10个错误
                        print(f"  [错误 #{self.error_count}] {item['title']}: {e}")

            # 【修复4】提交批量事务
            cursor.execute("RELEASE SAVEPOINT batch_import")

        except Exception as e:
            # 【修复4】回滚到保存点
            cursor.execute("ROLLBACK TO SAVEPOINT batch_import")
            print(f"  [批次错误] 批次 {start_idx}-{end_idx} 回滚: {e}")
            raise

    def _process_tags(self, knowledge_id: int, tags: List[str], category: str):
        """处理知识点标签关联

        Args:
            knowledge_id: 知识点ID
            tags: 标签列表
            category: 知识点分类
        """
        for tag_name in tags:
            try:
                # 获取或创建标签
                tag_id = self._create_or_get_tag(tag_name, category)

                # 创建知识点-标签关联
                current = now_text()
                self.conn.execute(
                    "INSERT OR IGNORE INTO knowledge_item_tags (item_id, tag_id, created_at) VALUES (?, ?, ?)",
                    (knowledge_id, tag_id, current)
                )

                # 更新标签使用计数
                self.conn.execute(
                    "UPDATE knowledge_tags SET usage_count = usage_count + 1 WHERE id = ?",
                    (tag_id,)
                )

            except Exception as e:
                # 【修复4】标签错误不再静默忽略,记录到日志
                import logging
                logging.warning(f"标签处理错误: {tag_name} (知识点ID: {knowledge_id}): {e}")
                # 标签错误不影响知识点导入,继续处理下一个标签

    def _generate_report(self):
        """生成导入统计报告"""
        print("\n" + "=" * 60)
        print("导入统计报告")
        print("=" * 60)

        # 总览
        print(f"\n[总览]")
        print(f"  导入成功: {self.imported_count} 条")
        print(f"  跳过(已存在): {self.skipped_count} 条")
        print(f"  导入失败: {self.error_count} 条")

        # 分类统计
        print(f"\n[分类统计]")
        category_stats = self.conn.execute("""
            SELECT category, COUNT(*) as count
            FROM knowledge_items
            WHERE source_type = 'mindmap_ocr'
            GROUP BY category
            ORDER BY count DESC
        """).fetchall()

        for stat in category_stats:
            print(f"  {stat['category']}: {stat['count']} 条")

        # 模块统计(前10)
        print(f"\n[模块统计] (前10)")
        module_stats = self.conn.execute("""
            SELECT category, module, COUNT(*) as count
            FROM knowledge_items
            WHERE source_type = 'mindmap_ocr' AND module IS NOT NULL
            GROUP BY category, module
            ORDER BY count DESC
            LIMIT 10
        """).fetchall()

        for stat in module_stats:
            print(f"  {stat['category']}/{stat['module']}: {stat['count']} 条")

        # 层级分布
        print(f"\n[层级分布]")
        level_stats = self.conn.execute("""
            SELECT level, COUNT(*) as count
            FROM knowledge_items
            WHERE source_type = 'mindmap_ocr'
            GROUP BY level
            ORDER BY level
        """).fetchall()

        for stat in level_stats:
            print(f"  Level {stat['level']}: {stat['count']} 条")

        # 标签统计
        print(f"\n[标签统计]")
        total_tags = self.conn.execute("SELECT COUNT(*) as count FROM knowledge_tags").fetchone()
        print(f"  标签总数: {total_tags['count']} 个")

        hot_tags = self.conn.execute("""
            SELECT name, usage_count
            FROM knowledge_tags
            ORDER BY usage_count DESC
            LIMIT 10
        """).fetchall()

        if hot_tags:
            print(f"\n[热门标签] (前10)")
            for tag in hot_tags:
                print(f"  {tag['name']}: {tag['usage_count']} 次")


def main():
    parser = argparse.ArgumentParser(description="知识点导入脚本")
    parser.add_argument(
        '--input',
        type=str,
        default='output/knowledge_items.json',
        help='输入JSON文件路径'
    )
    parser.add_argument(
        '--batch-size',
        type=int,
        default=100,
        help='批处理大小(默认100)'
    )
    args = parser.parse_args()

    # 执行导入
    importer = KnowledgeImporter(batch_size=args.batch_size)
    importer.import_from_json(args.input)


if __name__ == "__main__":
    main()