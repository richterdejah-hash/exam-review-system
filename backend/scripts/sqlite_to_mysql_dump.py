from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app.mysql_schema import MYSQL_SCHEMA, MYSQL_TABLES


def quote_name(name: str) -> str:
    return f"`{name.replace('`', '``')}`"


def mysql_value(value: Any) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float)):
        return str(value)
    text = str(value).replace("\\", "\\\\").replace("'", "''")
    return f"'{text}'"


def sqlite_table_names(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        """
    ).fetchall()
    return {row["name"] for row in rows}


def export_mysql_dump(sqlite_path: Path, output_path: Path, include_drop: bool) -> None:
    if not sqlite_path.exists():
        raise FileNotFoundError(f"SQLite 数据库不存在：{sqlite_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(sqlite_path) as conn:
        conn.row_factory = sqlite3.Row
        existing_tables = sqlite_table_names(conn)

        lines: list[str] = [
            "SET NAMES utf8mb4;",
            "SET FOREIGN_KEY_CHECKS=0;",
            "",
        ]

        if include_drop:
            for table_name in reversed(MYSQL_TABLES):
                lines.append(f"DROP TABLE IF EXISTS {quote_name(table_name)};")
            lines.append("")

        lines.extend([MYSQL_SCHEMA.strip(), ""])

        for table_name in MYSQL_TABLES:
            if table_name not in existing_tables:
                continue
            rows = conn.execute(f"SELECT * FROM {quote_name(table_name)}").fetchall()
            if not rows:
                continue
            columns = rows[0].keys()
            column_sql = ", ".join(quote_name(column) for column in columns)
            for row in rows:
                values_sql = ", ".join(mysql_value(row[column]) for column in columns)
                lines.append(f"INSERT INTO {quote_name(table_name)} ({column_sql}) VALUES ({values_sql});")
            lines.append("")

        lines.append("SET FOREIGN_KEY_CHECKS=1;")
        output_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="导出 SQLite 旧数据为 MySQL SQL 文件")
    parser.add_argument("--sqlite", default="backend/data/exam_review.db", help="SQLite 数据库路径")
    parser.add_argument("--output", default="output/mysql/exam_review_mysql_dump.sql", help="输出 SQL 文件路径")
    parser.add_argument("--drop", action="store_true", help="导出 DROP TABLE 语句，适合全量重建测试库")
    args = parser.parse_args()

    export_mysql_dump(Path(args.sqlite), Path(args.output), args.drop)
    print(f"MySQL dump exported: {args.output}")


if __name__ == "__main__":
    main()
