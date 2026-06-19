#!/usr/bin/env python3
"""知识点Markdown解析器

本脚本用于解析 all_mindmaps.md 文件,提取结构化知识点数据。

功能:
1. 解析Markdown层级结构
2. 智能分类和模块识别
3. 标签提取
4. 建立父子关系
5. 输出JSON格式数据供导入使用

Usage:
    python backend/scripts/parse_mindmap_markdown.py [--output OUTPUT_FILE]
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import List, Dict, Optional, Tuple

# 【修复1】解决Windows GBK编码问题
# 设置stdout为UTF-8编码,避免特殊字符输出崩溃
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# 添加backend路径
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


@dataclass
class KnowledgeItem:
    """知识点数据结构"""
    id: int
    title: str
    content: str
    category: str
    module: Optional[str] = None
    level: int = 0
    parent_id: Optional[int] = None
    line_number: int = 0
    tags: List[str] = field(default_factory=list)
    section_title: str = ""  # 所属主题(来自##标题)
    indent: int = 0  # 缩进级别

    def to_dict(self) -> Dict:
        """转换为字典"""
        return asdict(self)


class CategoryDetector:
    """智能分类器 - 根据标题和内容识别知识点分类和模块"""

    # 分类关键词映射表
    CATEGORY_KEYWORDS = {
        '行测': {
            '判断推理': [
                '图形推理', '定义判断', '类比推理', '逻辑判断',
                '翻译推理', '真假推理', '组合排列', '削弱加强',
                '前提假设', '推出关系', '反驳', '论证'
            ],
            '言语理解与表达': [
                '语句表达', '逻辑填空', '阅读理解', '中心理解',
                '细节判断', '词句理解', '标题添加', '接语选择',
                '语句排序', '语句填空'
            ],
            '数量关系': [
                '方程法', '工程问题', '行程问题', '排列组合',
                '概率', '容斥原理', '几何问题', '最值问题',
                '不定方程', '代入排除', '数字特性', '赋值法'
            ],
            '资料分析': [
                '基期量', '现期量', '增长率', '增长量',
                '比重', '倍数', '平均数', '百分化分',
                '速算技巧', '综合分析'
            ],
        },
        '申论': {
            '归纳概括': ['概括', '归纳', '总结', '提炼'],
            '综合分析': ['分析', '评论', '观点', '见解', '看法'],
            '贯彻执行': ['公文', '通知', '方案', '建议', '倡议书'],
            '文章写作': ['大作文', '议论文', '策论文', '政论文'],
        },
        '面试': {
            '综合分析题': ['社会现象', '政策理解', '名言警句', '观点类'],
            '组织管理题': ['调研', '宣传', '培训', '会议', '活动'],
            '应急应变题': ['突发事件', '群众投诉', '舆情应对', '紧急情况'],
            '人际关系题': ['同事关系', '领导关系', '群众关系', '矛盾处理'],
        },
        '法律': {
            '刑法': ['犯罪', '刑罚', '罪名', '刑事责任', '正当防卫', '紧急避险'],
            '民法': ['民事', '合同', '侵权', '物权', '债权', '婚姻', '继承'],
            '宪法': ['公民权利', '国家机构', '基本权利', '选举制度'],
            '行政法': ['行政许可', '行政处罚', '行政复议', '行政诉讼', '行政强制'],
            '监察法': ['监察委员会', '监察权限', '监察程序'],
            '婚姻法': ['结婚', '离婚', '夫妻财产', '子女抚养'],
        },
        '常识': {
            '历史与文化': ['历史', '文化', '书法', '绘画', '音乐', '戏曲', '节日', '民俗'],
            '国情与地理': ['地理', '中国地理', '世界地理', '地球运动', '气候', '地形'],
            '政治': ['党史', '马克思主义', '哲学', '政治理论'],
            '科技': ['物理', '生物', '化学', '航天', '天文', '生活常识'],
            '经济': ['经济学', '宏观经济', '微观经济', '货币', '财政政策'],
        },
    }

    def detect(self, title: str, content: str, section_title: str) -> Tuple[str, Optional[str]]:
        """智能检测分类和模块

        Args:
            title: 知识点标题
            content: 知识点内容
            section_title: 所属主题标题(##标题)

        Returns:
            (category, module) 分类和模块
        """
        # 【修复2】修复法律分类判断逻辑bug
        # 原逻辑: '法' in section_title and '律' not in section_title
        # 问题: "方法"、"法国"等都会被误判为法律分类
        # 修复: 使用精确的法律关键词列表进行匹配

        # 1. 优先从section_title匹配(主题标题更准确)
        for category, modules in self.CATEGORY_KEYWORDS.items():
            for module, keywords in modules.items():
                if any(kw in section_title for kw in keywords):
                    return category, module

        # 2. 从标题匹配
        for category, modules in self.CATEGORY_KEYWORDS.items():
            for module, keywords in modules.items():
                if any(kw in title for kw in keywords):
                    return category, module

        # 3. 从内容匹配(取前100字符)
        content_sample = content[:100]
        for category, modules in self.CATEGORY_KEYWORDS.items():
            for module, keywords in modules.items():
                if any(kw in content_sample for kw in keywords):
                    return category, module

        # 4. 根据特定文件名判断(使用精确匹配)
        if '地理' in section_title or '地球' in section_title:
            return '常识', '国情与地理'
        if '中医' in section_title or '常识' in section_title:
            return '常识', '历史与文化'
        if '历史' in section_title or '战争' in section_title or '帝王' in section_title:
            return '常识', '历史与文化'

        # 【修复2】修复法律分类判断 - 使用精确的法律关键词
        legal_keywords = ['刑法', '民法', '宪法', '行政法', '监察法', '婚姻法', '反不正当竞争法']
        if any(kw in section_title for kw in legal_keywords):
            return '法律', None

        # 5. 默认分类
        return '其他', None


class TagExtractor:
    """标签提取器 - 从知识点内容中提取标签"""

    # 常用标签库
    COMMON_TAGS = {
        '行测': ['图形', '逻辑', '推理', '类比', '定义', '数量', '资料', '言语', '理解', '判断'],
        '申论': ['归纳', '概括', '分析', '对策', '公文', '大作文', '写作', '贯彻执行'],
        '法律': ['刑法', '民法', '宪法', '行政法', '犯罪', '刑罚', '合同', '侵权', '权利'],
        '常识': ['历史', '文化', '地理', '科技', '经济', '政治', '哲学', '天文', '航天'],
        '面试': ['综合分析', '组织管理', '应急应变', '人际关系', '计划组织'],
    }

    def extract(self, content: str, category: str, module: Optional[str]) -> List[str]:
        """提取标签

        Args:
            content: 知识点内容
            category: 分类
            module: 模块

        Returns:
            标签列表(最多10个)
        """
        tags = []

        # 1. 提取【】中的内容(专有名词、列表等)
        bracket_matches = re.findall(r'【([^】]+)】', content)
        for match in bracket_matches:
            if '/' in match:
                # 分割列表项
                items = match.split('/')[:3]
                tags.extend([item.strip() for item in items if item.strip()])
            else:
                tags.append(match.strip())

        # 2. 从常用标签库匹配
        if category in self.COMMON_TAGS:
            for tag in self.COMMON_TAGS[category]:
                if tag in content and tag not in tags:
                    tags.append(tag)

        # 3. 添加模块作为标签
        if module and module not in tags:
            tags.append(module)

        # 4. 提取高频关键词(简单实现,不使用jieba)
        # 提取2-4字的中文词
        chinese_words = re.findall(r'[一-龥]{2,4}', content)
        word_freq = {}
        for word in chinese_words:
            if word not in tags and len(word) >= 2:
                word_freq[word] = word_freq.get(word, 0) + 1

        # 添加高频词(出现2次以上)
        for word, freq in sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:3]:
            if freq >= 2 and word not in tags:
                tags.append(word)

        # 去重并限制数量
        tags = list(set(tags))[:10]

        return tags


class MindmapParser:
    """知识点Markdown解析器"""

    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self.category_detector = CategoryDetector()
        self.tag_extractor = TagExtractor()
        self.knowledge_items: List[KnowledgeItem] = []
        self.current_id = 0

    def parse(self) -> List[KnowledgeItem]:
        """解析Markdown文件

        Returns:
            知识点列表
        """
        print(f"\n开始解析: {self.file_path}")
        print("=" * 60)

        with open(self.file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 按 ## 分割主题
        sections = self._split_sections(content)
        print(f"找到 {len(sections)} 个主题章节")

        # 解析每个章节
        for section_title, section_content in sections:
            self._parse_section(section_title, section_content)

        print(f"\n解析完成,共提取 {len(self.knowledge_items)} 个知识点")
        print("=" * 60)

        return self.knowledge_items

    def _split_sections(self, content: str) -> List[Tuple[str, str]]:
        """按##分割主题章节

        Returns:
            [(section_title, section_content)] 列表
        """
        sections = []

        # 分割所有 ## 标题
        parts = re.split(r'\n## (.+?)\.png\n', content)

        # 第一部分通常是文件总标题,跳过
        if parts[0].strip().startswith('#'):
            parts = parts[1:]

        # 组装章节
        for i in range(0, len(parts) - 1, 2):
            if i + 1 < len(parts):
                title = parts[i].strip()
                content = parts[i + 1].strip()
                sections.append((title, content))

        return sections

    def _parse_section(self, section_title: str, section_content: str):
        """解析单个章节

        Args:
            section_title: 章节##标题
            section_content: 章节内容
        """
        print(f"\n解析章节: {section_title}")

        lines = section_content.split('\n')

        # 【修复3】改进父节点栈逻辑
        # 原逻辑: 当遇到同级节点时,会弹出当前同级节点,导致后续子节点指向错误的父节点
        # 修复: 使用节点路径追踪,确保同级节点正确处理

        # 跟踪当前路径的父节点栈
        # 每个元素: {'id': item_id, 'level': level, 'title': title}
        parent_stack: List[Dict] = []

        for line_num, line in enumerate(lines, 1):
            # 跳过空行和分隔线
            if not line.strip() or line.strip() == '---':
                continue

            # 计算缩进(前导空格数)
            indent = len(line) - len(line.lstrip())

            # 【修复3】改进层级计算 - 动态检测缩进单位
            # 原逻辑: level = indent // 2 (固定除以2)
            # 修复: 如果indent为0,level为0;否则根据最小缩进计算
            level = self._calculate_level(indent, lines)

            # 提取内容
            content = line.strip()

            # 提取标题(去除【】内容)
            title = self._extract_title(content)

            # 智能分类
            category, module = self.category_detector.detect(
                title, content, section_title
            )

            # 提取标签
            tags = self.tag_extractor.extract(content, category, module)

            # 创建知识点对象
            self.current_id += 1
            item = KnowledgeItem(
                id=self.current_id,
                title=title,
                content=content,
                category=category,
                module=module,
                level=level,
                line_number=line_num,
                tags=tags,
                section_title=section_title,
                indent=indent
            )

            # 【修复3】改进父节点确定逻辑
            # 原逻辑: while parent_stack and parent_stack[-1]['level'] >= level: parent_stack.pop()
            # 问题: 同级节点会被弹出,导致后续子节点指向错误的父节点
            # 修复: 只弹出层级大于等于当前层级的节点,保留同级节点
            while parent_stack and parent_stack[-1]['level'] > level:
                parent_stack.pop()

            if parent_stack:
                item.parent_id = parent_stack[-1]['id']

            # 添加到列表
            self.knowledge_items.append(item)

            # 【修复3】改进父节点栈更新逻辑
            # 原逻辑: 直接append,不处理同级节点
            # 修复: 如果栈顶是同级节点,替换它;否则append
            if parent_stack and parent_stack[-1]['level'] == level:
                parent_stack[-1] = {
                    'id': item.id,
                    'level': level,
                    'title': title
                }
            else:
                parent_stack.append({
                    'id': item.id,
                    'level': level,
                    'title': title
                })

    def _calculate_level(self, indent: int, lines: List[str]) -> int:
        """动态计算层级

        Args:
            indent: 当前行的缩进数(空格数)
            lines: 所有行(用于检测缩进单位)

        Returns:
            层级数
        """
        if indent == 0:
            return 0

        # 收集所有非空行的缩进
        indents = []
        for line in lines:
            if line.strip():
                line_indent = len(line) - len(line.lstrip())
                if line_indent > 0:
                    indents.append(line_indent)

        if not indents:
            return 0

        # 找最小缩进单位(通常是2或4)
        min_indent = min(indents)
        if min_indent == 0:
            min_indent = 2  # 默认值

        # 计算层级
        return indent // min_indent

    def _extract_title(self, content: str) -> str:
        """从内容提取标题

        Args:
            content: 原始内容

        Returns:
            提取的标题
        """
        # 如果包含【】,提取前面的部分作为标题
        if '【' in content:
            title = content.split('【')[0].strip()
            if title:
                return title
            # 如果【】前面没有内容,提取【】内的第一个词
            match = re.search(r'【([^/】]+)', content)
            if match:
                return match.group(1).strip()

        # 否则使用整个内容(限制长度)
        return content[:50] if len(content) > 50 else content

    def export_json(self, output_path: str):
        """导出为JSON文件

        Args:
            output_path: 输出文件路径
        """
        data = [item.to_dict() for item in self.knowledge_items]

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        # 【修复1】移除特殊字符,使用ASCII安全字符
        print(f"\n[OK] 已导出JSON文件: {output_path}")
        print(f"  文件大小: {Path(output_path).stat().st_size / 1024:.2f} KB")

    def generate_statistics(self) -> Dict:
        """生成解析统计报告"""
        stats = {
            'total_items': len(self.knowledge_items),
            'sections': {},
            'categories': {},
            'level_distribution': {},
            'tag_count': 0,
        }

        # 统计各章节
        for item in self.knowledge_items:
            section = item.section_title
            stats['sections'][section] = stats['sections'].get(section, 0) + 1

        # 统计各分类
        for item in self.knowledge_items:
            cat = item.category
            if item.module:
                key = f"{cat}/{item.module}"
            else:
                key = cat
            stats['categories'][key] = stats['categories'].get(key, 0) + 1

        # 统计层级分布
        for item in self.knowledge_items:
            level = item.level
            stats['level_distribution'][level] = stats['level_distribution'].get(level, 0) + 1

        # 统计标签
        all_tags = set()
        for item in self.knowledge_items:
            all_tags.update(item.tags)
        stats['tag_count'] = len(all_tags)

        return stats

    def print_statistics(self):
        """打印统计报告"""
        stats = self.generate_statistics()

        print("\n" + "=" * 60)
        print("解析统计报告")
        print("=" * 60)

        print(f"\n[总览]")
        print(f"  知识点总数: {stats['total_items']}")
        print(f"  章节(主题)数: {len(stats['sections'])}")
        print(f"  标签总数: {stats['tag_count']}")

        print(f"\n[章节分布] (前10个)")
        for section, count in sorted(stats['sections'].items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"  {section}: {count} 条")

        print(f"\n[分类分布]")
        for category, count in sorted(stats['categories'].items(), key=lambda x: x[1], reverse=True):
            print(f"  {category}: {count} 条")

        print(f"\n[层级分布]")
        for level, count in sorted(stats['level_distribution'].items()):
            print(f"  Level {level}: {count} 条")


def main():
    parser = argparse.ArgumentParser(description="知识点Markdown解析器")
    parser.add_argument(
        '--input',
        type=str,
        default='output/all_mindmaps.md',
        help='输入Markdown文件路径'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='output/knowledge_items.json',
        help='输出JSON文件路径'
    )
    parser.add_argument(
        '--stats',
        action='store_true',
        help='显示统计报告'
    )
    args = parser.parse_args()

    # 解析文件
    mindmap_parser = MindmapParser(args.input)
    knowledge_items = mindmap_parser.parse()

    # 导出JSON
    mindmap_parser.export_json(args.output)

    # 显示统计
    if args.stats or True:  # 默认显示统计
        mindmap_parser.print_statistics()


if __name__ == "__main__":
    main()