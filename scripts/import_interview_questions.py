import json
import sqlite3
from datetime import datetime
from pathlib import Path

# 读取面试真题数据
json_path = Path(__file__).parent.parent / "output" / "interview_questions.json"
with open(json_path, "r", encoding="utf-8") as f:
    questions = json.load(f)

# 连接数据库
db_path = Path(__file__).parent.parent / "backend" / "data" / "exam_review.db"
conn = sqlite3.connect(db_path)

current = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

cursor = conn.cursor()
for q in questions:
    cursor.execute(
        """
        INSERT INTO interview_questions (
            question_type, title, content, reference_points, difficulty,
            source, deleted, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?)
        """,
        (
            q["question_type"],
            q["title"],
            q["content"],
            q["reference_points"],
            q["difficulty"],
            q["source"],
            current,
            current,
        ),
    )

conn.commit()

# 查询统计
cursor.execute("SELECT COUNT(*) FROM interview_questions WHERE deleted = 0")
total = cursor.fetchone()[0]

cursor.execute(
    "SELECT question_type, COUNT(*) as cnt FROM interview_questions WHERE deleted = 0 GROUP BY question_type"
)
type_stats = cursor.fetchall()

conn.close()

print(f"成功插入 {len(questions)} 道面试真题")
print(f"数据库中共有 {total} 道面试题目")
print("\n各题型统计：")
for question_type, count in type_stats:
    print(f"  {question_type}: {count} 道")
