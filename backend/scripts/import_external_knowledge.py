#!/usr/bin/env python3
"""导入外部公考资料到知识库。

从系统外部资料目录读取 Markdown、图片、.emmx 思维导图，导入到 knowledge_items 表。
支持幂等导入：基于 source_path 和 content_hash 判断是否已存在，重复运行不会重复插入。

Usage:
    python backend/scripts/import_external_knowledge.py [--dry-run] [--source-dir DIR]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

# Add backend app to path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.database import encode_json, get_connection, now_text

# 默认外部资料目录（相对于当前脚本所在位置的父目录的父目录）
DEFAULT_SOURCE_DIR = Path(__file__).resolve().parents[2].parent.parent

# 系统静态附件目录
ATTACHMENT_DIR = Path(__file__).resolve().parents[2] / "static" / "attachments"

# 知识库分类映射
CATEGORY_MAP = {
    "申论": "申论",
    "行测": "行测",
    "面试": "面试",
    "doc": "选岗流程",
    "img": "其他",
    "Home.md": "其他",
    "隐私保护.md": "其他",
    "联系我们.md": "其他",
}


def compute_hash(content: str | bytes) -> str:
    """计算内容的 SHA256 哈希。"""
    if isinstance(content, str):
        content = content.encode("utf-8")
    return hashlib.sha256(content).hexdigest()


def infer_category(source_path: Path) -> str:
    """根据来源路径推断知识条目分类。"""
    path_str = str(source_path)
    for key, category in CATEGORY_MAP.items():
        if key in path_str:
            return category
    # 根据父目录名称判断
    parent_name = source_path.parent.name
    if parent_name in ["申论", "行测", "面试"]:
        return parent_name
    # 根据文件名判断
    filename = source_path.name
    if filename in CATEGORY_MAP:
        return CATEGORY_MAP[filename]
    return "其他"


def infer_module(source_path: Path) -> str | None:
    """根据来源路径推断知识条目模块。"""
    parts = source_path.parts
    # 尝试从路径中提取模块名（二级目录）
    if len(parts) >= 3:
        module_candidate = parts[-2] if parts[-2] not in ["申论", "行测", "面试", "doc", "img"] else None
        if module_candidate:
            return module_candidate
    return None


def read_markdown_content(file_path: Path) -> str:
    """读取 Markdown 文件内容。"""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        print(f"[WARN] 读取 Markdown 文件失败: {file_path} - {e}")
        return ""


def copy_attachment(source_path: Path, target_dir: Path) -> str | None:
    """复制附件文件到系统静态目录，返回相对路径。"""
    try:
        # 确保目标目录存在
        target_dir.mkdir(parents=True, exist_ok=True)
        # 生成目标文件名（保留原始扩展名）
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        hash_prefix = compute_hash(str(source_path))[:8]
        target_name = f"{timestamp}_{hash_prefix}_{source_path.name}"
        target_path = target_dir / target_name
        # 复制文件
        shutil.copy2(source_path, target_path)
        # 返回相对路径（相对于附件目录）
        return target_name
    except Exception as e:
        print(f"[WARN] 复制附件失败: {source_path} - {e}")
        return None


def extract_title_from_markdown(content: str, fallback: str) -> str:
    """从 Markdown 内容中提取标题（第一行或第一级标题）。"""
    lines = content.strip().split("\n")
    for line in lines[:10]:  # 只看前 10 行
        line = line.strip()
        if line.startswith("# "):
            return line[2:].strip()
        if line and not line.startswith("#") and len(line) < 100:
            return line
    return fallback


def extract_tags_from_content(content: str) -> list[str]:
    """从 Markdown 内容中提取标签（关键词）。"""
    tags = []
    # 简单提取：查找常见关键词
    keywords = [
        "图形推理", "逻辑判断", "资料分析", "言语理解", "数量关系",
        "归纳概括", "综合分析", "贯彻执行", "文章写作",
        "综合分析题", "组织管理题", "应急应变题", "人际关系题",
        "公告解读", "岗位筛选", "报名流程", "体检", "政审",
        "基层治理", "乡村振兴", "数字政府", "营商环境", "高质量发展",
    ]
    content_lower = content.lower()
    for keyword in keywords:
        if keyword.lower() in content_lower:
            tags.append(keyword)
    return tags[:5]  #最多 5 个标签


def should_skip_path(path: Path) -> bool:
    """判断路径是否应该跳过。"""
    # 跳过隐藏文件、缓存、git、node_modules 等
    skip_patterns = [
        ".git",
        ".gitignore",
        ".gitattributes",
        "node_modules",
        ".cache",
        ".idea",
        ".vscode",
        "__pycache__",
        "*.pyc",
        "*.pyo",
        ".DS_Store",
        "Thumbs.db",
        "LICENSE",
        ".env",
        "*.json",
        "*.yaml",
        "*.yml",
        "*.toml",
        "*.ini",
        "*.cfg",
    ]
    name = path.name
    for pattern in skip_patterns:
        if pattern in name or name.startswith("."):
            return True
    # 跳过脚本文件
    if path.suffix in [".py", ".sh", ".bat", ".cmd", ".ps1"]:
        return True
    # 跳过 README、CONTRIBUTING 等文档说明文件（可选）
    # 但我们希望导入 README 作为知识条目
    return False


def scan_source_directory(source_dir: Path) -> list[Path]:
    """扫描源目录，返回待导入的文件列表。"""
    candidates = []
    allowed_extensions = {".md", ".markdown", ".txt", ".png", ".jpg", ".jpeg", ".gif", ".emmx", ".pdf"}

    for root, dirs, files in os.walk(source_dir):
        # 过滤目录
        dirs[:] = [d for d in dirs if not should_skip_path(Path(root) / d)]
        for file in files:
            file_path = Path(root) / file
            if should_skip_path(file_path):
                continue
            ext = file_path.suffix.lower()
            if ext in allowed_extensions:
                candidates.append(file_path)

    return candidates


def import_file(
    file_path: Path,
    source_dir: Path,
    dry_run: bool = False,
) -> dict[str, Any] | None:
    """导入单个文件到知识库。"""
    ext = file_path.suffix.lower()

    # 根据文件类型处理
    if ext in [".md", ".markdown", ".txt"]:
        # Markdown/文本文件：作为正文导入
        content = read_markdown_content(file_path)
        if not content.strip():
            print(f"[SKIP] 文件内容为空: {file_path}")
            return None

        title = extract_title_from_markdown(content, file_path.stem)
        category = infer_category(file_path)
        module = infer_module(file_path)
        content_type = "markdown"
        content_hash = compute_hash(content)
        tags = extract_tags_from_content(content)
        attachment_path = None

    elif ext in [".png", ".jpg", ".jpeg", ".gif", ".emmx", ".pdf"]:
        # 图片/思维导图/PDF：作为附件导入，正文为文件名说明
        if dry_run:
            print(f"[DRY-RUN] 会复制附件: {file_path}")
            title = file_path.stem
            category = infer_category(file_path)
            module = infer_module(file_path)
            content = f"附件文件：{file_path.name}"
            content_type = "attachment"
            content_hash = compute_hash(str(file_path))
            tags = []
            attachment_path = f"attachments/{file_path.name}"
        else:
            attachment_rel = copy_attachment(file_path, ATTACHMENT_DIR)
            if not attachment_rel:
                return None
            title = file_path.stem
            category = infer_category(file_path)
            module = infer_module(file_path)
            content = f"附件文件：{file_path.name}"
            content_type = "attachment"
            content_hash = compute_hash(str(file_path))
            tags = []
            attachment_path = attachment_rel
    else:
        print(f"[SKIP] 不支持的文件类型: {file_path}")
        return None

    # 构建相对路径（相对于 source_dir）
    try:
        source_rel_path = str(file_path.relative_to(source_dir))
    except ValueError:
        source_rel_path = str(file_path)

    result = {
        "title": title,
        "category": category,
        "module": module,
        "content": content,
        "source_path": source_rel_path,
        "attachment_path": attachment_path,
        "content_type": content_type,
        "tags": tags,
        "content_hash": content_hash,
    }

    if dry_run:
        print(f"[DRY-RUN] 会导入: {source_rel_path} -> {category}/{title}")
        return result

    # 检查是否已存在（基于 source_path 和 content_hash）
    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM knowledge_items WHERE source_path = ? AND content_hash = ?",
            (source_rel_path, content_hash),
        ).fetchone()
        if existing:
            print(f"[SKIP] 已存在: {source_rel_path} (ID={existing['id']})")
            return None

        # 插入新记录
        current = now_text()
        conn.execute(
            """
            INSERT INTO knowledge_items (
                title, category, module, content, source_path, attachment_path,
                content_type, tags, content_hash, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                title,
                category,
                module,
                content,
                source_rel_path,
                attachment_path,
                content_type,
                encode_json(tags),
                content_hash,
                current,
                current,
            ),
        )
        inserted_id = conn.execute(
            "SELECT id FROM knowledge_items WHERE source_path = ? AND content_hash = ?",
            (source_rel_path, content_hash),
        ).fetchone()["id"]

    print(f"[OK] 已导入: {source_rel_path} -> ID={inserted_id} ({category}/{title})")
    result["id"] = inserted_id
    return result


def main():
    parser = argparse.ArgumentParser(description="导入外部公考资料到知识库")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="仅扫描和预览，不实际导入",
    )
    parser.add_argument(
        "--source-dir",
        type=str,
        default=str(DEFAULT_SOURCE_DIR),
        help=f"外部资料目录路径，默认为 {DEFAULT_SOURCE_DIR}",
    )
    args = parser.parse_args()

    source_dir = Path(args.source_dir).resolve()
    if not source_dir.exists():
        print(f"[ERROR] 源目录不存在: {source_dir}")
        sys.exit(1)

    print(f"[INFO] 开始扫描源目录: {source_dir}")
    print(f"[INFO] Dry-run 模式: {args.dry_run}")

    # 扫描文件
    candidates = scan_source_directory(source_dir)
    print(f"[INFO] 找到 {len(candidates)} 个待处理文件")

    # 按分类统计
    category_counts: dict[str, int] = {}
    for file_path in candidates:
        cat = infer_category(file_path)
        category_counts[cat] = category_counts.get(cat, 0) + 1

    print("[INFO] 分类预览:")
    for cat, count in sorted(category_counts.items()):
        print(f"  {cat}: {count} 个文件")

    # 导入文件
    imported = []
    skipped = 0
    for file_path in candidates:
        result = import_file(file_path, source_dir, dry_run=args.dry_run)
        if result:
            imported.append(result)
        else:
            skipped += 1

    print("\n" + "=" * 60)
    print(f"[SUMMARY] 处理完成:")
    print(f"  扫描文件: {len(candidates)}")
    print(f"  成功导入: {len(imported)}")
    print(f"  跳过/失败: {skipped}")

    if args.dry_run:
        print("\n[DRY-RUN] 这是预览模式，未实际导入数据。")
        print("请去掉 --dry-run 参数执行实际导入。")

    # 输出导入详情
    if imported and not args.dry_run:
        print("\n[INFO] 已导入条目详情:")
        for item in imported[:10]:  # 只显示前 10 条
            print(f"  ID={item.get('id')} | {item['category']} | {item['title']}")
        if len(imported) > 10:
            print(f"  ... 还有 {len(imported) - 10} 条")


if __name__ == "__main__":
    main()