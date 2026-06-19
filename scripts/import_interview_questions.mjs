import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import Database from 'better-sqlite3';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// 读取面试真题数据
const jsonPath = path.join(__dirname, '..', 'output', 'interview_questions.json');
const questions = JSON.parse(fs.readFileSync(jsonPath, 'utf-8'));

// 连接数据库
const dbPath = path.join(__dirname, '..', 'backend', 'data', 'exam_review.db');
const db = new Database(dbPath);

const current = new Date().toISOString().replace('T', ' ').slice(0, 19);

// 准备插入语句
const insertStmt = db.prepare(`
    INSERT INTO interview_questions (
        question_type, title, content, reference_points, difficulty,
        source, deleted, created_at, updated_at
    ) VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?)
`);

// 使用事务批量插入
const insertMany = db.transaction((items) => {
    for (const q of items) {
        insertStmt.run(
            q.question_type,
            q.title,
            q.content,
            q.reference_points,
            q.difficulty,
            q.source,
            current,
            current
        );
    }
});

insertMany(questions);

// 查询统计
const total = db.prepare("SELECT COUNT(*) as cnt FROM interview_questions WHERE deleted = 0").get().cnt;
const typeStats = db.prepare(`
    SELECT question_type, COUNT(*) as cnt
    FROM interview_questions
    WHERE deleted = 0
    GROUP BY question_type
`).all();

db.close();

console.log(`成功插入 ${questions.length} 道面试真题`);
console.log(`数据库中共有 ${total} 道面试题目`);
console.log('\n各题型统计：');
for (const row of typeStats) {
    console.log(`  ${row.question_type}: ${row.cnt} 道`);
}
