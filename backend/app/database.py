from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
from collections.abc import Iterable
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

import pymysql
from dotenv import load_dotenv

from .mysql_schema import MYSQL_SCHEMA


BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")

DEFAULT_DATABASE_URL = "mysql://root:root@127.0.0.1:3306/exam_review?charset=utf8mb4"
DEFAULT_USER_EMAIL = os.getenv("DEFAULT_USER_EMAIL", "admin@example.com").strip().lower()
DEFAULT_USER_PASSWORD = os.getenv("DEFAULT_USER_PASSWORD", "admin123456")
PASSWORD_ITERATIONS = 260_000


class DbRow(dict):
    """同时兼容 sqlite3.Row 的字符串键和数字下标读取。"""

    def __getitem__(self, key: Any) -> Any:
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)


class MySQLCursor:
    def __init__(self, cursor: pymysql.cursors.Cursor):
        self._cursor = cursor

    @property
    def lastrowid(self) -> int | None:
        return self._cursor.lastrowid

    @property
    def rowcount(self) -> int:
        return self._cursor.rowcount

    def fetchone(self) -> DbRow | None:
        row = self._cursor.fetchone()
        if row is None:
            return None
        return self._wrap_row(row)

    def fetchall(self) -> list[DbRow]:
        return [self._wrap_row(row) for row in self._cursor.fetchall()]

    def _wrap_row(self, row: tuple[Any, ...]) -> DbRow:
        if not self._cursor.description:
            return DbRow()
        keys = [column[0] for column in self._cursor.description]
        return DbRow(zip(keys, row))


class MySQLConnection:
    def __init__(self, conn: pymysql.connections.Connection):
        self._conn = conn

    def __enter__(self) -> "MySQLConnection":
        return self

    def __exit__(self, exc_type: Any, exc: Any, _traceback: Any) -> None:
        if exc_type is None:
            self._conn.commit()
        else:
            self._conn.rollback()
        self._conn.close()

    def execute(self, sql: str, params: Iterable[Any] | None = None) -> MySQLCursor:
        cursor = self._conn.cursor()
        mysql_sql = _translate_sql(sql)
        if params is None:
            cursor.execute(mysql_sql)
        else:
            cursor.execute(mysql_sql, tuple(params))
        return MySQLCursor(cursor)

    def executemany(self, sql: str, params: Iterable[Iterable[Any]]) -> MySQLCursor:
        cursor = self._conn.cursor()
        cursor.executemany(_translate_sql(sql), [tuple(item) for item in params])
        return MySQLCursor(cursor)

    def executescript(self, script: str) -> None:
        for statement in _split_sql_script(script):
            try:
                self.execute(statement)
            except pymysql.err.OperationalError as exc:
                # 初始化可能被重复调用，重复索引/列不应中断启动。
                if exc.args and exc.args[0] in {1050, 1060, 1061}:
                    continue
                raise


def _database_url() -> str:
    database_url = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL).strip()
    if database_url.startswith("sqlite:"):
        # 运行时不再使用 SQLite，保留友好错误避免误连旧库。
        return DEFAULT_DATABASE_URL
    return database_url


def _parse_mysql_url(database_url: str) -> dict[str, Any]:
    parsed = urlparse(database_url)
    if parsed.scheme not in {"mysql", "mysql+pymysql"}:
        raise RuntimeError("DATABASE_URL 必须使用 mysql:// 或 mysql+pymysql://")
    query = parse_qs(parsed.query)
    return {
        "host": parsed.hostname or "127.0.0.1",
        "port": parsed.port or 3306,
        "user": unquote(parsed.username or "root"),
        "password": unquote(parsed.password or ""),
        "database": (parsed.path or "/exam_review").lstrip("/") or "exam_review",
        "charset": query.get("charset", ["utf8mb4"])[0],
    }


def _raw_connect(config: dict[str, Any], include_database: bool = True) -> pymysql.connections.Connection:
    connect_config = {
        "host": config["host"],
        "port": config["port"],
        "user": config["user"],
        "password": config["password"],
        "charset": config["charset"],
        "autocommit": False,
    }
    if include_database:
        connect_config["database"] = config["database"]
    return pymysql.connect(**connect_config)


def _ensure_database(config: dict[str, Any]) -> None:
    try:
        conn = _raw_connect(config)
        conn.close()
    except pymysql.err.OperationalError as exc:
        if not exc.args or exc.args[0] != 1049:
            raise
        conn = _raw_connect(config, include_database=False)
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{config['database']}` "
                    "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
            conn.commit()
        finally:
            conn.close()


def get_connection() -> MySQLConnection:
    config = _parse_mysql_url(_database_url())
    _ensure_database(config)
    return MySQLConnection(_raw_connect(config))


def _translate_sql(sql: str) -> str:
    """把项目现有 SQLite 风格 SQL 转成 PyMySQL 参数风格。"""

    return sql.replace("?", "%s")


def _split_sql_script(script: str) -> list[str]:
    statements: list[str] = []
    current: list[str] = []
    in_string = False
    quote = ""
    for char in script:
        if in_string:
            current.append(char)
            if char == quote:
                in_string = False
            continue
        if char in {"'", '"'}:
            in_string = True
            quote = char
            current.append(char)
            continue
        if char == ";":
            statement = "".join(current).strip()
            if statement:
                statements.append(statement)
            current = []
            continue
        current.append(char)
    statement = "".join(current).strip()
    if statement:
        statements.append(statement)
    return statements


def now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def today_text() -> str:
    return date.today().isoformat()


def rows_to_dicts(rows: list[DbRow]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]


def row_to_dict(row: DbRow | None) -> dict[str, Any] | None:
    return dict(row) if row else None


def encode_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def decode_json(value: str | None, fallback: Any = None) -> Any:
    if not value:
        return fallback
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return fallback


def hash_password(password: str) -> str:
    """使用 PBKDF2 保存密码，不在数据库中存储明文密码。"""

    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PASSWORD_ITERATIONS,
    ).hex()
    return f"pbkdf2_sha256${PASSWORD_ITERATIONS}${salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations_text, salt, digest = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        candidate = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            int(iterations_text),
        ).hex()
        return hmac.compare_digest(candidate, digest)
    except (ValueError, TypeError):
        return False


def _has_column(conn: MySQLConnection, table_name: str, column_name: str) -> bool:
    row = conn.execute(f"SHOW COLUMNS FROM `{table_name}` LIKE ?", (column_name,)).fetchone()
    return row is not None


def _ensure_column(conn: MySQLConnection, table_name: str, column_name: str, definition: str) -> None:
    if not _has_column(conn, table_name, column_name):
        conn.execute(f"ALTER TABLE `{table_name}` ADD COLUMN `{column_name}` {definition}")


def _ensure_default_user(conn: MySQLConnection) -> int:
    row = conn.execute("SELECT id FROM users ORDER BY id LIMIT 1").fetchone()
    if row:
        return int(row["id"])
    current = now_text()
    cursor = conn.execute(
        """
        INSERT INTO users (
            username, email, password_hash, role, is_active, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "本地管理员",
            DEFAULT_USER_EMAIL,
            hash_password(DEFAULT_USER_PASSWORD),
            "admin",
            1,
            current,
            current,
        ),
    )
    return int(cursor.lastrowid or 1)


def _migrate_existing_schema(conn: MySQLConnection, default_user_id: int) -> None:
    user_scoped_tables = [
        "user_profiles",
        "positions",
        "announcements",
        "xingce_practice_records",
        "xingce_error_reviews",
        "shenlun_answers",
        "materials",
        "mock_exams",
        "interview_practice_records",
        "professional_practice_records",
        "professional_notes",
        "study_plans",
        "study_reviews",
    ]
    for table_name in user_scoped_tables:
        _ensure_column(conn, table_name, "user_id", f"BIGINT NOT NULL DEFAULT {default_user_id}")
        conn.execute(f"UPDATE `{table_name}` SET user_id = ? WHERE user_id IS NULL", (default_user_id,))

    _ensure_column(conn, "professional_subject_questions", "user_id", "BIGINT NOT NULL DEFAULT 0")
    conn.execute(
        """
        UPDATE professional_subject_questions
        SET user_id = 0
        WHERE source = '系统示例题'
        """
    )
    _ensure_column(conn, "ai_call_logs", "user_id", "BIGINT")
    _ensure_column(conn, "interview_practice_records", "video_metrics", "TEXT")
    _ensure_column(conn, "interview_practice_records", "video_score_range", "VARCHAR(100)")
    _ensure_column(conn, "interview_practice_records", "has_video", "TINYINT NOT NULL DEFAULT 0")

    for column_name, definition in {
        "attachment_path": "VARCHAR(500)",
        "difficulty": "VARCHAR(50)",
        "exam_frequency": "VARCHAR(50)",
        "source_type": "VARCHAR(80) DEFAULT 'manual'",
        "deleted": "TINYINT NOT NULL DEFAULT 0",
    }.items():
        _ensure_column(conn, "knowledge_items", column_name, definition)


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(MYSQL_SCHEMA)
        default_user_id = _ensure_default_user(conn)
        _migrate_existing_schema(conn, default_user_id)
    seed_db(default_user_id)


def seed_db(default_user_id: int = 1) -> None:
    """为空库补齐最小可用数据，避免新 MySQL 环境打开后没有任务和题库。"""

    current = now_text()
    today = date.today()
    registration_end = (today + timedelta(days=14)).isoformat()
    written_exam_date = (today + timedelta(days=72)).isoformat()
    score_release_date = (today + timedelta(days=108)).isoformat()
    interview_date = (today + timedelta(days=132)).isoformat()

    with get_connection() as conn:
        profile = conn.execute(
            "SELECT * FROM user_profiles WHERE user_id = ? ORDER BY id LIMIT 1",
            (default_user_id,),
        ).fetchone()
        if not profile:
            conn.execute(
                """
                INSERT INTO user_profiles (
                    user_id, target_exam, target_region, target_position_direction, current_stage,
                    daily_study_minutes, current_xingce_level, current_shenlun_level,
                    need_professional_subject, entered_interview, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    default_user_id,
                    "2026省考",
                    "山东",
                    "综合管理",
                    "强化刷题",
                    180,
                    "资料分析正确率待提升，图形推理需要稳定速度。",
                    "归纳概括有基础，综合分析需要加强结构化表达。",
                    1,
                    0,
                    current,
                    current,
                ),
            )
        elif not profile.get("target_exam"):
            conn.execute(
                """
                UPDATE user_profiles
                SET target_exam = ?, target_region = ?, target_position_direction = ?,
                    current_stage = ?, daily_study_minutes = ?,
                    current_xingce_level = ?, current_shenlun_level = ?,
                    need_professional_subject = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    "2026省考",
                    "山东",
                    "综合管理",
                    "强化刷题",
                    180,
                    "资料分析正确率待提升，图形推理需要稳定速度。",
                    "归纳概括有基础，综合分析需要加强结构化表达。",
                    1,
                    current,
                    profile["id"],
                ),
            )

        position_count = conn.execute(
            "SELECT COUNT(*) FROM positions WHERE user_id = ? AND deleted = 0",
            (default_user_id,),
        ).fetchone()[0]
        if position_count == 0:
            conn.execute(
                """
                INSERT INTO positions (
                    user_id, exam_name, recruit_unit, position_name, recruit_count,
                    education_requirement, major_requirement, political_requirement,
                    grassroots_requirement, fresh_graduate_only, need_professional_subject,
                    previous_interview_score, previous_competition_ratio, match_result,
                    match_reason, announcement_date, registration_end, written_exam_date,
                    deleted, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    default_user_id,
                    "2026山东省考",
                    "济南市基层综合管理单位",
                    "综合管理岗",
                    2,
                    "本科及以上",
                    "不限",
                    "不限",
                    "不限",
                    0,
                    1,
                    78.5,
                    "68:1",
                    "稳",
                    "专业限制少，竞争会偏高，建议作为主攻岗位持续跟踪。",
                    today.isoformat(),
                    registration_end,
                    written_exam_date,
                    0,
                    current,
                    current,
                ),
            )

        announcement_count = conn.execute(
            "SELECT COUNT(*) FROM announcements WHERE user_id = ? AND deleted = 0",
            (default_user_id,),
        ).fetchone()[0]
        if announcement_count == 0:
            conn.execute(
                """
                INSERT INTO announcements (
                    user_id, exam_name, announcement_url, announcement_date,
                    registration_start, registration_end, payment_deadline,
                    admission_ticket_date, written_exam_date, score_release_date,
                    interview_date, reminder_enabled, deleted, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    default_user_id,
                    "2026山东省考",
                    "",
                    today.isoformat(),
                    (today + timedelta(days=7)).isoformat(),
                    registration_end,
                    (today + timedelta(days=18)).isoformat(),
                    (today + timedelta(days=60)).isoformat(),
                    written_exam_date,
                    score_release_date,
                    interview_date,
                    1,
                    0,
                    current,
                    current,
                ),
            )

        xingce_count = conn.execute("SELECT COUNT(*) FROM xingce_questions WHERE deleted = 0").fetchone()[0]
        if xingce_count == 0:
            conn.execute(
                """
                INSERT INTO xingce_questions (
                    module, sub_module, question_type, stem, options, answer,
                    explanation, difficulty, source, deleted, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "资料分析",
                    "增长率",
                    "单选题",
                    "2025年某地一般公共预算收入为560亿元，2024年为500亿元。该地预算收入同比增长率为：",
                    encode_json(["A. 10%", "B. 12%", "C. 14%", "D. 16%"]),
                    "B",
                    "增长率=(560-500)/500=12%。资料分析题先找现期值和基期值，再代入公式。",
                    "基础",
                    "系统默认题",
                    0,
                    current,
                    current,
                ),
            )

        shenlun_count = conn.execute("SELECT COUNT(*) FROM shenlun_questions WHERE deleted = 0").fetchone()[0]
        if shenlun_count == 0:
            conn.execute(
                """
                INSERT INTO shenlun_questions (
                    question_type, material, requirement, word_limit, reference_answer,
                    scoring_points, source, deleted, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "归纳概括",
                    "某地推进基层治理数字化，建立群众诉求平台、网格员走访机制和部门联动处置流程。但也存在重复填报、数据壁垒、老人使用不便等问题。",
                    "根据给定资料，概括基层治理数字化的成效和问题。要求全面准确，条理清晰，不超过200字。",
                    200,
                    "成效：诉求渠道更畅通，问题处置更协同，基层服务更精细。问题：重复填报增加负担，部门数据共享不足，老年群体使用门槛较高。",
                    encode_json(["成效完整", "问题准确", "条理清晰", "语言简洁"]),
                    "系统默认题",
                    0,
                    current,
                    current,
                ),
            )

        professional_count = conn.execute(
            "SELECT COUNT(*) FROM professional_subject_questions WHERE deleted = 0"
        ).fetchone()[0]
        if professional_count == 0:
            conn.execute(
                """
                INSERT INTO professional_subject_questions (
                    user_id, subject, knowledge_point, stem, options, answer,
                    explanation, difficulty, source, deleted, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    0,
                    "行政执法",
                    "行政处罚程序",
                    "行政机关作出行政处罚决定前，应当依法履行哪项程序？",
                    encode_json(["A. 告知程序", "B. 任意程序", "C. 备案程序", "D. 内部审批即可"]),
                    "A",
                    "行政处罚前应告知当事人拟处罚内容、事实理由依据，以及陈述申辩权。",
                    "基础",
                    "系统默认题",
                    0,
                    current,
                    current,
                ),
            )

        note_count = conn.execute(
            "SELECT COUNT(*) FROM professional_notes WHERE user_id = ? AND deleted = 0",
            (default_user_id,),
        ).fetchone()[0]
        if note_count == 0:
            conn.execute(
                """
                INSERT INTO professional_notes (
                    user_id, subject, title, content, source, favorite, deleted, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    default_user_id,
                    "行政执法",
                    "行政处罚告知程序",
                    "作出处罚前，应告知当事人拟处罚内容、事实、理由、依据，并保障陈述申辩权。",
                    "系统默认速记卡",
                    1,
                    0,
                    current,
                    current,
                ),
            )

        plan_count = conn.execute(
            "SELECT COUNT(*) FROM study_plans WHERE user_id = ? AND plan_date = ? AND deleted = 0",
            (default_user_id, today_text()),
        ).fetchone()[0]
        if plan_count == 0:
            tasks = [
                {"title": "资料分析增长率 20 题", "module": "行测", "done": False},
                {"title": "申论归纳概括 1 道", "module": "申论", "done": False},
                {"title": "专业科目速记卡 15 分钟", "module": "专业科目", "done": False},
                {"title": "错题复盘 20 分钟", "module": "复盘", "done": False},
            ]
            conn.execute(
                """
                INSERT INTO study_plans (
                    user_id, plan_date, plan_type, tasks, ai_suggestion,
                    completion_status, deleted, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    default_user_id,
                    today_text(),
                    "每日",
                    encode_json(tasks),
                    "今天先稳住资料分析公式，再用申论小题训练概括结构。",
                    "进行中",
                    0,
                    current,
                    current,
                ),
            )
