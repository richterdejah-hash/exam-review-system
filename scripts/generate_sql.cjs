const fs = require('fs');
const path = require('path');

// 读取面试真题数据
const jsonPath = path.join(__dirname, '..', 'output', 'interview_questions.json');
const questions = JSON.parse(fs.readFileSync(jsonPath, 'utf-8'));

const current = new Date().toISOString().replace('T', ' ').slice(0, 19);

// 生成SQL语句
let sqlStatements = [];

for (const q of questions) {
    const escapedContent = q.content.replace(/'/g, "''").replace(/\n/g, '\\n');
    const escapedReference = q.reference_points.replace(/'/g, "''").replace(/\n/g, '\\n');
    const escapedTitle = q.title.replace(/'/g, "''");

    sqlStatements.push(
        `INSERT INTO interview_questions (question_type, title, content, reference_points, difficulty, source, deleted, created_at, updated_at) VALUES ('${q.question_type}', '${escapedTitle}', '${escapedContent}', '${escapedReference}', '${q.difficulty}', '${q.source}', 0, '${current}', '${current}');`
    );
}

// 输出SQL文件
const sqlContent = sqlStatements.join('\n');
fs.writeFileSync(path.join(__dirname, '..', 'output', 'insert_interview_questions.sql'), sqlContent, 'utf-8');

console.log(`生成了 ${sqlStatements.length} 条INSERT语句`);
console.log('SQL文件已保存到 output/insert_interview_questions.sql');
