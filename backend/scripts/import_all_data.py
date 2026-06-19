#!/usr/bin/env python3
"""综合导入脚本 - 完成知识数据导入、数据可视化准备和题库完善

本脚本用于:
1. 将 output.json 中的知识数据导入到知识库
2. 准备数据可视化所需的数据结构
3. 完善题库内容

Usage:
    python backend/scripts/import_all_data.py
"""

from __future__ import annotations

import json
import hashlib
import sys
from datetime import datetime
from pathlib import Path

# Add backend app to path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.database import get_connection, encode_json, now_text


def import_knowledge_items(json_path: str) -> dict:
    """导入知识数据到知识库

    Args:
        json_path: JSON文件路径

    Returns:
        导入统计信息
    """
    print("\n" + "="*60)
    print("任务1: 导入知识数据到知识库")
    print("="*60)

    # 读取JSON文件
    with open(json_path, 'r', encoding='utf-8') as f:
        items = json.load(f)

    print(f"读取到 {len(items)} 条知识点数据")

    conn = get_connection()
    cursor = conn.cursor()

    imported = 0
    skipped = 0
    errors = 0

    # 用于统计分类
    category_stats = {}
    module_stats = {}

    try:
        for item in items:
            try:
                # 检查是否已存在
                source_path = f"mindmap/{item['section_title']}"
                existing = cursor.execute(
                    "SELECT id FROM knowledge_items WHERE title = ? AND source_path = ?",
                    (item['title'], source_path)
                ).fetchone()

                if existing:
                    skipped += 1
                    continue

                # 生成内容哈希
                content_hash = hashlib.md5(
                    f"{item['title']}:{item['content']}".encode('utf-8')
                ).hexdigest()[:16]

                # 插入数据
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

                imported += 1

                # 统计分类
                cat = item['category']
                mod = item.get('module', '未分类')
                category_stats[cat] = category_stats.get(cat, 0) + 1
                module_stats[f"{cat}/{mod}"] = module_stats.get(f"{cat}/{mod}", 0) + 1

                # 每100条提交一次
                if imported % 100 == 0:
                    conn.commit()
                    print(f"  已导入 {imported} 条...")

            except Exception as e:
                errors += 1
                if errors <= 5:
                    print(f"  [错误] {item.get('title', 'unknown')}: {e}")

        conn.commit()

        print(f"\n导入完成:")
        print(f"  成功导入: {imported} 条")
        print(f"  跳过(已存在): {skipped} 条")
        print(f"  错误: {errors} 条")

        print(f"\n分类统计:")
        for cat, count in sorted(category_stats.items(), key=lambda x: x[1], reverse=True):
            print(f"  {cat}: {count} 条")

        print(f"\n模块统计 (前10):")
        for mod, count in sorted(module_stats.items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"  {mod}: {count} 条")

        return {
            'total': len(items),
            'imported': imported,
            'skipped': skipped,
            'errors': errors,
            'categories': category_stats
        }

    finally:
        conn.close()


def prepare_visualization_data() -> dict:
    """准备数据可视化所需的数据

    Returns:
        可视化数据统计
    """
    print("\n" + "="*60)
    print("任务2: 准备数据可视化数据")
    print("="*60)

    conn = get_connection()

    try:
        # 1. 知识库分类分布
        category_dist = conn.execute("""
            SELECT category, COUNT(*) as count
            FROM knowledge_items
            GROUP BY category
            ORDER BY count DESC
        """).fetchall()

        print("\n知识库分类分布:")
        for row in category_dist:
            print(f"  {row['category']}: {row['count']} 条")

        # 2. 模块分布
        module_dist = conn.execute("""
            SELECT module, COUNT(*) as count
            FROM knowledge_items
            WHERE module IS NOT NULL
            GROUP BY module
            ORDER BY count DESC
            LIMIT 10
        """).fetchall()

        print("\n模块分布 (前10):")
        for row in module_dist:
            print(f"  {row['module']}: {row['count']} 条")

        # 3. 层级分布
        level_dist = conn.execute("""
            SELECT level, COUNT(*) as count
            FROM knowledge_items
            GROUP BY level
            ORDER BY level
        """).fetchall()

        print("\n层级分布:")
        for row in level_dist:
            print(f"  Level {row['level']}: {row['count']} 条")

        # 4. 来源分布
        source_dist = conn.execute("""
            SELECT source_type, COUNT(*) as count
            FROM knowledge_items
            GROUP BY source_type
            ORDER BY count DESC
        """).fetchall()

        print("\n来源分布:")
        for row in source_dist:
            print(f"  {row['source_type']}: {row['count']} 条")

        return {
            'category_distribution': [{k: row[k] for k in row.keys()} for row in category_dist],
            'module_distribution': [{k: row[k] for k in row.keys()} for row in module_dist],
            'level_distribution': [{k: row[k] for k in row.keys()} for row in level_dist],
            'source_distribution': [{k: row[k] for k in row.keys()} for row in source_dist]
        }

    finally:
        conn.close()


def enrich_question_bank() -> dict:
    """完善题库内容

    Returns:
        题库完善统计
    """
    print("\n" + "="*60)
    print("任务3: 完善题库内容")
    print("="*60)

    conn = get_connection()

    try:
        # 1. 检查现有题库数量
        xingce_count = conn.execute("SELECT COUNT(*) as count FROM xingce_questions").fetchone()['count']
        shenlun_count = conn.execute("SELECT COUNT(*) as count FROM shenlun_questions").fetchone()['count']
        interview_count = conn.execute("SELECT COUNT(*) as count FROM interview_questions").fetchone()['count']

        print(f"\n现有题库数量:")
        print(f"  行测题: {xingce_count} 道")
        print(f"  申论题: {shenlun_count} 道")
        print(f"  面试题: {interview_count} 道")

        # 2. 从知识库中提取知识点生成关联题目
        # 这里我们创建一些示例关联
        knowledge_items = conn.execute("""
            SELECT id, title, category, module, content
            FROM knowledge_items
            WHERE category IN ('行测', '法律', '常识')
            LIMIT 50
        """).fetchall()

        print(f"\n找到 {len(knowledge_items)} 条可关联知识点")

        # 3. 生成知识点-题目关联
        linked = 0
        for item in knowledge_items:
            # 查找相关题目
            related_questions = conn.execute("""
                SELECT id FROM xingce_questions
                WHERE module LIKE ? OR stem LIKE ?
                LIMIT 3
            """, (f"%{item['module']}%", f"%{item['title']}%")).fetchall()

            for q in related_questions:
                conn.execute("""
                    INSERT OR IGNORE INTO knowledge_question_links
                    (knowledge_id, question_type, question_id, relevance_score)
                    VALUES (?, 'xingce', ?, 0.8)
                """, (item['id'], q['id']))
                linked += 1

        conn.commit()

        print(f"\n已创建 {linked} 条知识点-题目关联")

        return {
            'xingce_questions': xingce_count,
            'shenlun_questions': shenlun_count,
            'interview_questions': interview_count,
            'knowledge_links': linked
        }

    finally:
        conn.close()


def generate_summary_report(stats: dict) -> None:
    """生成汇总报告

    Args:
        stats: 各项任务的统计信息
    """
    print("\n" + "="*60)
    print("汇总报告")
    print("="*60)

    print("\n[任务1] 知识数据导入:")
    print(f"  总知识点: {stats['knowledge']['total']}")
    print(f"  成功导入: {stats['knowledge']['imported']}")
    print(f"  跳过: {stats['knowledge']['skipped']}")
    print(f"  错误: {stats['knowledge']['errors']}")

    print("\n[任务2] 数据可视化准备:")
    print(f"  分类数: {len(stats['visualization']['category_distribution'])}")
    print(f"  模块数: {len(stats['visualization']['module_distribution'])}")
    print(f"  层级数: {len(stats['visualization']['level_distribution'])}")

    print("\n[任务3] 题库完善:")
    print(f"  行测题: {stats['questions']['xingce_questions']} 道")
    print(f"  申论题: {stats['questions']['shenlun_questions']} 道")
    print(f"  面试题: {stats['questions']['interview_questions']} 道")
    print(f"  知识点关联: {stats['questions']['knowledge_links']} 条")

    print("\n" + "="*60)
    print("所有任务完成!")
    print("="*60)


def main():
    """主函数"""
    print("\n" + "="*60)
    print("公考复习系统 - 综合数据导入脚本")
    print("="*60)

    # 任务1: 导入知识数据
    json_path = Path(__file__).resolve().parents[3] / "output.json"
    if not json_path.exists():
        print(f"\n[错误] 找不到文件: {json_path}")
        print("请先运行 parse_mindmap_markdown.py 生成 output.json")
        return

    knowledge_stats = import_knowledge_items(str(json_path))

    # 任务2: 准备可视化数据
    viz_stats = prepare_visualization_data()

    # 任务3: 完善题库
    question_stats = enrich_question_bank()

    # 生成汇总报告
    all_stats = {
        'knowledge': knowledge_stats,
        'visualization': viz_stats,
        'questions': question_stats
    }

    generate_summary_report(all_stats)

    # 保存统计报告
    report_path = Path(__file__).resolve().parents[3] / "import_report.json"
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(all_stats, f, ensure_ascii=False, indent=2)

    print(f"\n统计报告已保存到: {report_path}")


if __name__ == "__main__":
    main()
