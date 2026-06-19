"""
行测真题批量导入脚本
将 output/xingce_questions_batch.json 中的题目数据导入到数据库
"""
import json
import sqlite3
from pathlib import Path
from datetime import datetime


def get_db_path() -> Path:
    """获取数据库路径"""
    base_dir = Path(__file__).resolve().parents[1]
    return base_dir / "data" / "exam_review.db"


def encode_json(value) -> str:
    """将 Python 对象编码为 JSON 字符串"""
    return json.dumps(value, ensure_ascii=False)


def now_text() -> str:
    """获取当前时间字符串"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def import_questions(json_file: Path, db_path: Path) -> int:
    """
    从 JSON 文件导入题目到数据库

    Args:
        json_file: JSON 文件路径
        db_path: 数据库文件路径

    Returns:
        导入的题目数量
    """
    # 读取 JSON 文件
    with open(json_file, "r", encoding="utf-8") as f:
        questions = json.load(f)

    # 连接数据库
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 获取当前时间
    current = now_text()

    # 准备插入数据
    imported_count = 0
    for q in questions:
        # 检查题目是否已存在（根据题干判断）
        cursor.execute(
            "SELECT COUNT(*) FROM xingce_questions WHERE stem = ? AND deleted = 0",
            (q["stem"],)
        )
        if cursor.fetchone()[0] > 0:
            print(f"题目已存在，跳过: {q['stem'][:50]}...")
            continue

        # 插入题目
        cursor.execute(
            """
            INSERT INTO xingce_questions (
                module, sub_module, question_type, stem, options, answer,
                explanation, difficulty, source, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                q["module"],
                q["sub_module"],
                q["question_type"],
                q["stem"],
                encode_json(q["options"]),
                q["answer"],
                q["explanation"],
                q["difficulty"],
                q["source"],
                current,
                current,
            )
        )
        imported_count += 1
        print(f"导入题目: [{q['module']}-{q['sub_module']}] {q['stem'][:50]}...")

    # 提交事务
    conn.commit()
    conn.close()

    return imported_count


def main():
    """主函数"""
    # 获取文件路径
    base_dir = Path(__file__).resolve().parents[1]
    json_file = base_dir / "output" / "xingce_questions_batch.json"
    db_path = get_db_path()

    # 检查 JSON 文件是否存在
    if not json_file.exists():
        print(f"JSON 文件不存在: {json_file}")
        return

    print(f"开始导入行测真题...")
    print(f"JSON 文件: {json_file}")
    print(f"数据库: {db_path}")
    print("-" * 60)

    # 导入题目
    imported_count = import_questions(json_file, db_path)

    print("-" * 60)
    print(f"导入完成！共导入 {imported_count} 道题目")

    # 统计各模块题目数量
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT module, COUNT(*) as count
        FROM xingce_questions
        WHERE deleted = 0
        GROUP BY module
        ORDER BY count DESC
        """
    )
    print("\n题库统计:")
    for row in cursor.fetchall():
        print(f"  {row[0]}: {row[1]} 题")

    cursor.execute("SELECT COUNT(*) FROM xingce_questions WHERE deleted = 0")
    total = cursor.fetchone()[0]
    print(f"\n总计: {total} 题")

    conn.close()


if __name__ == "__main__":
    main()
