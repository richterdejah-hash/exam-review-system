#!/usr/bin/env python3
"""简化版知识点解析脚本 - 用于测试

使用标准库,无需额外依赖
"""

import json
import re
from pathlib import Path
from datetime import datetime

def parse_all_mindmaps(input_file, output_file):
    """解析all_mindmaps.md文件"""
    print(f"\n开始解析: {input_file}")
    print("=" * 60)

    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # 按##分割主题
    sections = re.split(r'\n## (.+?)\.png\n', content)

    # 跳过第一个元素(文件标题)
    if sections[0].strip().startswith('#'):
        sections = sections[1:]

    knowledge_items = []
    item_id = 0
    stats = {
        'sections': 0,
        'categories': {}
    }

    # 处理每个主题
    for i in range(0, len(sections) - 1, 2):
        if i + 1 >= len(sections):
            break

        section_title = sections[i].strip()
        section_content = sections[i + 1].strip()

        stats['sections'] += 1
        print(f"处理章节 [{stats['sections']}]: {section_title}")

        # 解析分类
        category = detect_category(section_title)
        if category not in stats['categories']:
            stats['categories'][category] = 0

        # 解析每行内容
        lines = section_content.split('\n')
        parent_stack = []

        for line_num, line in enumerate(lines, 1):
            line = line.rstrip()
            if not line or line.strip() == '---':
                continue

            # 计算缩进和层级
            indent = len(line) - len(line.lstrip())
            level = indent // 2
            content_text = line.strip()

            # 提取标题
            if '【' in content_text:
                title = content_text.split('【')[0].strip()
                if not title:
                    match = re.search(r'【([^/】]+)', content_text)
                    title = match.group(1) if match else content_text[:30]
            else:
                title = content_text[:50]

            # 提取标签
            tags = extract_tags(content_text, category)

            # 确定父节点
            while parent_stack and parent_stack[-1]['level'] >= level:
                parent_stack.pop()

            parent_id = parent_stack[-1]['id'] if parent_stack else None

            # 创建知识点
            item_id += 1
            knowledge_items.append({
                'id': item_id,
                'title': title,
                'content': content_text,
                'category': category,
                'module': None,
                'level': level,
                'parent_id': parent_id,
                'line_number': line_num,
                'tags': tags,
                'section_title': section_title,
                'indent': indent
            })

            stats['categories'][category] += 1

            # 更新父节点栈
            parent_stack.append({'id': item_id, 'level': level})

    # 导出JSON
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(knowledge_items, f, ensure_ascii=False, indent=2)

    print(f"\n✓ 解析完成")
    print(f"  章节(主题)数: {stats['sections']}")
    print(f"  知识点总数: {len(knowledge_items)}")
    print(f"\n[分类分布]")
    for cat, count in sorted(stats['categories'].items(), key=lambda x: x[1], reverse=True):
        print(f"  {cat}: {count} 条")
    print(f"\n✓ 已导出JSON: {output_file}")
    print(f"  文件大小: {Path(output_file).stat().st_size / 1024:.2f} KB")

    return knowledge_items


def detect_category(section_title):
    """检测分类"""
    title_lower = section_title.lower()

    # 行测关键词
    xingce_keywords = ['图形推理', '定义判断', '类比推理', '逻辑判断',
                      '数量关系', '资料分析', '言语理解', '语句表达',
                      '逻辑填空', '阅读理解']

    # 法律关键词
    law_keywords = ['刑法', '宪法', '民法', '行政法', '婚姻法',
                   '监察法', '反不正当竞争']

    # 常识关键词
    common_keywords = ['地理', '中医', '历史', '书法', '绘画', '音乐',
                      '戏曲', '节日', '物理', '生物', '生活常识',
                      '天体', '气候', '航天', '天文']

    # 申论关键词
    shenlun_keywords = ['申论']

    # 面试关键词
    interview_keywords = ['面试']

    # 经济关键词
    economy_keywords = ['经济', '宏观调控', '货币']

    # 政治关键词
    politics_keywords = ['党史', '哲学', '马克思主义']

    # 匹配
    for kw in xingce_keywords:
        if kw in section_title:
            return '行测'

    for kw in law_keywords:
        if kw in section_title:
            return '法律'

    for kw in common_keywords:
        if kw in section_title:
            return '常识'

    for kw in shenlun_keywords:
        if kw in section_title:
            return '申论'

    for kw in interview_keywords:
        if kw in section_title:
            return '面试'

    for kw in economy_keywords:
        if kw in section_title:
            return '经济'

    for kw in politics_keywords:
        if kw in section_title:
            return '政治'

    return '其他'


def extract_tags(content, category):
    """提取标签"""
    tags = []

    # 提取【】中的内容
    bracket_matches = re.findall(r'【([^】]+)】', content)
    for match in bracket_matches:
        if '/' in match:
            items = match.split('/')[:3]
            tags.extend([item.strip() for item in items if item.strip()])
        else:
            tags.append(match.strip())

    # 限制数量
    return tags[:5]


if __name__ == "__main__":
    import sys

    input_file = sys.argv[1] if len(sys.argv) > 1 else 'output/all_mindmaps.md'
    output_file = sys.argv[2] if len(sys.argv) > 2 else 'output/knowledge_items.json'

    parse_all_mindmaps(input_file, output_file)
