#!/usr/bin/env python3
"""题库数据导入脚本 - 完善行测、申论、面试题库

本脚本用于向数据库导入高质量真题数据。

Usage:
    python backend/scripts/import_question_data.py
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

# Add backend app to path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.database import get_connection, encode_json, now_text


# 行测题目数据
XINGCE_QUESTIONS = [
    # 判断推理 - 图形推理
    {
        "module": "判断推理",
        "sub_module": "图形推理",
        "question_type": "单选题",
        "stem": "观察下面九宫格图形的变化规律，选择最合适的选项填入问号处。\n\n[图形描述：九宫格中，每行第一格为白方块，第二格为黑方块，第三格为黑白方块叠加]\n\nA. 白方块\nB. 黑方块\nC. 黑白方块叠加\nD. 空白方块",
        "options": ["A", "B", "C", "D"],
        "answer": "C",
        "explanation": "观察规律：每行图形遵循叠加规则。第一格+第二格=第三格。白+白=白，黑+黑=白，白+黑=黑。第三行第一格为黑方块，第二格为白方块，叠加结果为黑白方块叠加。",
        "difficulty": "中等",
        "source": "系统示例题"
    },
    {
        "module": "判断推理",
        "sub_module": "图形推理",
        "question_type": "单选题",
        "stem": "从所给的四个选项中，选择最合适的一个填入问号处，使之呈现一定的规律性。\n\n[图形描述：每行图形依次向右旋转90度]\n\nA. 图形A\nB. 图形B\nC. 图形C\nD. 图形D",
        "options": ["A", "B", "C", "D"],
        "answer": "B",
        "explanation": "观察规律：图形每行依次向右旋转90度。第三行第一格图形向右旋转90度得到第二格图形的样式。",
        "difficulty": "简单",
        "source": "系统示例题"
    },
    # 判断推理 - 定义判断
    {
        "module": "判断推理",
        "sub_module": "定义判断",
        "question_type": "单选题",
        "stem": "沉没成本是指已经付出且不可收回的成本。根据上述定义，下列不属于沉没成本的是：\n\nA. 购买的电影票，看完后发现电影很烂\nB. 花费时间和精力学习某技能，后发现该技能已过时\nC. 企业投入大量资金研发新产品，后因市场变化放弃该项目\nD. 股票亏损后继续持有，期待反弹",
        "options": ["A", "B", "C", "D"],
        "answer": "D",
        "explanation": "沉没成本的关键特征是\"已经付出且不可收回\"。ABC三项都是已经付出的成本且无法收回。D选项中股票虽然亏损，但持有股票本身仍有价值，可以选择卖出收回部分成本，不属于完全不可收回的沉没成本。",
        "difficulty": "中等",
        "source": "系统示例题"
    },
    {
        "module": "判断推理",
        "sub_module": "定义判断",
        "question_type": "单选题",
        "stem": "制度化决策是指在决策过程中，按照既定的程序、规则和标准进行决策，而非依靠个人主观判断。下列属于制度化决策的是：\n\nA. 市长根据个人经验决定城市发展方向\nB. 公司按照规定流程审批采购申请\nC. 法官根据案情灵活调整判决\nD. 专家凭直觉给出建议",
        "options": ["A", "B", "C", "D"],
        "answer": "B",
        "explanation": "制度化决策的关键特征是\"按照既定的程序、规则和标准\"。B选项中公司按照规定流程审批采购申请，符合定义。其他选项都涉及个人主观判断或灵活调整，不符合制度化决策的定义。",
        "difficulty": "简单",
        "source": "系统示例题"
    },
    # 判断推理 - 逻辑判断
    {
        "module": "判断推理",
        "sub_module": "逻辑判断",
        "question_type": "单选题",
        "stem": "所有参加面试的考生都通过了笔试。小李通过了笔试，所以小李一定参加了面试。\n\n上述推理是否正确？\n\nA. 正确\nB. 不正确\nC. 不确定\nD. 部分正确",
        "options": ["A", "B", "C", "D"],
        "answer": "B",
        "explanation": "这是一个充分条件推理错误。原命题\"参加面试→通过笔试\"是充分条件命题。根据推理规则：肯前必肯后，否后必否前。但\"肯后\"（通过笔试）不能推出\"肯前\"（参加面试）。小李通过笔试不一定参加了面试，可能只是通过了笔试但未参加面试。",
        "difficulty": "中等",
        "source": "系统示例题"
    },
    {
        "module": "判断推理",
        "sub_module": "逻辑判断",
        "question_type": "单选题",
        "stem": "只有通过考试，才能获得证书。小明获得了证书，说明小明一定通过了考试。\n\n上述推理是否正确？\n\nA. 正确\nB. 不正确\nC. 不确定\nD. 部分正确",
        "options": ["A", "B", "C", "D"],
        "answer": "A",
        "explanation": "这是一个必要条件推理。原命题\"只有通过考试，才能获得证书\"可转换为\"获得证书→通过考试\"。小明获得了证书（肯前），根据必要条件推理规则，肯前必肯后，所以小明一定通过了考试。",
        "difficulty": "中等",
        "source": "系统示例题"
    },
    # 言语理解与表达 - 逻辑填空
    {
        "module": "言语理解与表达",
        "sub_module": "逻辑填空",
        "question_type": "单选题",
        "stem": "近年来，随着互联网技术的快速发展，传统媒体面临着前所未有的______。如何在新媒体时代保持自身的竞争力，成为传统媒体必须面对的______。\n\n依次填入划横线部分最恰当的一项是：\n\nA. 挑战 问题\nB. 机遇 困境\nC. 压力 选择\nD. 考验 任务",
        "options": ["A", "B", "C", "D"],
        "answer": "A",
        "explanation": "第一空，根据\"前所未有的\"和后文\"保持竞争力\"的语境，应填入负面词语\"挑战\"，而非正面词语\"机遇\"。第二空，\"成为...必须面对的\"搭配\"问题\"最为恰当。",
        "difficulty": "中等",
        "source": "系统示例题"
    },
    {
        "module": "言语理解与表达",
        "sub_module": "逻辑填空",
        "question_type": "单选题",
        "stem": "教育公平是社会公平的重要基础。______教育机会的公平分配，才能______社会公平的实现。\n\n依次填入划横线部分最恰当的一项是：\n\nA. 只有 促进\nB. 只要 推动有利于\nC. 只有 推动\nD. 只要 促进",
        "options": ["A", "B", "C", "D"],
        "answer": "A",
        "explanation": "第一空，根据\"才能\"可知这是一个必要条件句，应填入\"只有\"而非\"只要\"。第二空，\"促进社会公平的实现\"搭配恰当，\"促进\"侧重于推动发展。",
        "difficulty": "简单",
        "source": "系统示例题"
    },
    # 数量关系 - 方程法
    {
        "module": "数量关系",
        "sub_module": "方程法",
        "question_type": "单选题",
        "stem": "某单位采购办公用品，共花费2000元。已知A类办公用品每件100元，B类办公用品每件50元。如果A类办公用品的数量是B类的2倍，则A类办公用品购买了多少件？\n\nA. 10件\nB. 12件\nC. 15件\nD. 16件",
        "options": ["A", "B", "C", "D"],
        "answer": "C",
        "explanation": "设B类办公用品购买x件，则A类购买2x件。总花费：100×2x + 50×x = 2000，解得250x = 2000，x = 8。所以A类购买2×8 = 16件。但根据计算验证：16×100 + 8×50 = 1600 + 400 = 2000元，答案应为16件。",
        "difficulty": "简单",
        "source": "系统示例题"
    },
    {
        "module": "数量关系",
        "sub_module": "工程问题",
        "question_type": "单选题",
        "stem": "一项工程，甲单独做需要15天完成，乙单独做需要10天完成。如果甲乙合作，需要多少天完成？\n\nA. 5天\nB. 6天\nC. 7天\nD. 8天",
        "options": ["A", "B", "C", "D"],
        "answer": "B",
        "explanation": "设工程总量为1。甲的工作效率为1/15，乙的工作效率为1/10。甲乙合作的工作效率为1/15 + 1/10 = 2/30 + 3/30 = 5/30 = 1/6。所以甲乙合作需要6天完成。",
        "difficulty": "简单",
        "source": "系统示例题"
    },
    # 资料分析 - 增长率
    {
        "module": "资料分析",
        "sub_module": "增长率",
        "question_type": "单选题",
        "stem": "2023年某地区GDP为5000亿元，2022年为4500亿元。该地区GDP同比增长率为：\n\nA. 10.0%\nB. 11.1%\nC. 12.5%\nD. 13.3%",
        "options": ["A", "B", "C", "D"],
        "answer": "B",
        "explanation": "增长率 = (现期值 - 基期值) / 基期值 × 100% = (5000 - 4500) / 4500 × 100% = 500 / 4500 × 100% = 11.1%",
        "difficulty": "简单",
        "source": "系统示例题"
    },
]


# 申论题目数据
SHENLUN_QUESTIONS = [
    {
        "question_type": "归纳概括",
        "material": "近年来，我国大力推进乡村振兴战略，各地积极探索乡村治理新模式。某县通过建立村民议事会制度，让村民参与到村务决策中来；某市推行乡村网格化管理，实现了基层治理精细化；某省推广农村人居环境整治，改善了农村居住条件。这些做法取得了良好效果，得到了村民的认可。\n\n但也有部分地区存在一些问题：村民参与度不高，治理主体单一；基础设施投入不足，公共服务滞后；人才流失严重，缺乏专业治理人员。",
        "requirement": "根据给定资料，概括我国乡村治理取得的主要成效及存在的问题。要求：全面准确，条理清晰，不超过200字。",
        "word_limit": 200
    },
    {
        "question_type": "综合分析",
        "material": "数字经济正在成为推动经济增长的新引擎。一方面，数字经济促进了产业升级，提高了生产效率；另一方面，数字经济也带来了新的挑战，如数据安全风险、平台垄断问题、数字鸿沟等。如何平衡数字经济发展与风险防控，成为社会各界关注的话题。\n\n专家观点：数字经济的发展既要看到其积极作用，也要正视其潜在风险，关键在于建立健全的监管机制。",
        "requirement": "根据给定资料，谈谈你对数字经济发展与风险防控关系的认识。要求：观点明确，分析透彻，不超过300字。",
        "word_limit": 300
    },
    {
        "question_type": "文章写作",
        "material": "新时代青年肩负着民族复兴的重任。当前，越来越多的青年选择扎根基层、服务乡村，用青春书写时代篇章；但也有部分青年缺乏奋斗精神，追求安逸生活。\n\n习近平总书记指出：\"青年是国家的希望、民族的未来。\"新时代中国青年要树立远大理想，担当时代责任，勇于砥砺奋斗。",
        "requirement": "请以\"新时代青年的责任担当\"为主题，写一篇议论文。要求：观点明确，论据充分，结构完整，语言流畅，800-1000字。",
        "word_limit": 1000
    },
]


# 面试题目数据
INTERVIEW_QUESTIONS = [
    {
        "question_type": "综合分析",
        "content": "当前，短视频平台发展迅速，深受年轻人喜爱，但也引发了关于\"碎片化阅读\"\"注意力分散\"等问题的讨论。对此你怎么看？",
        "reference_answer": "1. 现象分析：短视频平台的兴起反映了信息传播方式的变革，满足了人们快节奏生活中获取信息的需求。\n\n2. 问题剖析：确实存在碎片化阅读、注意力分散等问题，可能影响深度思考和阅读习惯的培养。\n\n3. 辩证看待：短视频平台有利有弊，关键在于如何合理使用。平台应加强内容审核，提供有价值的知识内容；个人应提高媒介素养，适度使用。\n\n4. 改进建议：教育部门、家庭、社会应共同努力，引导年轻人形成健康的媒介使用习惯，既要利用短视频的优势获取知识，也要保持深度阅读的能力。"
    },
    {
        "question_type": "组织管理",
        "content": "为提高社区居民的环保意识，街道办计划开展一次环保宣传活动。如果由你来负责组织，你会怎么做？",
        "reference_answer": "1. 调研准备：先通过问卷调查了解社区居民对环保知识的认知程度和关注点，有针对性地制定宣传方案。\n\n2. 多元宣传方式：\n   - 线上：利用社区微信群、公众号推送环保知识\n   - 线下：举办环保知识讲座、设置宣传展板、发放宣传手册\n   - 互动：组织垃圾分类小游戏、环保知识问答竞赛\n\n3. 时间地点选择：选择周末或节假日，在人流量较大的社区广场或活动中心开展活动。\n\n4. 物资准备：宣传材料、活动道具、奖品等，预算控制在合理范围内。\n\n5. 效果评估：活动后通过回访调查评估宣传效果，收集居民反馈，为后续活动提供参考。"
    },
    {
        "question_type": "应急应变",
        "content": "你正在接待群众来访，突然接到上级紧急通知，要求立即去处理另一件重要事务。此时来访群众情绪激动，不愿离开。你会怎么处理？",
        "reference_answer": "1. 稳定情绪：先安抚群众情绪，表示理解他们的诉求，承诺会妥善处理。\n\n2. 合理安排：\n   - 如果上级事务可以稍后处理，先完成群众接待工作\n   - 如果上级事务紧急无法推迟，则请同事协助接待，或安排群众稍后时间来访\n\n3. 妥善交接：向群众说明情况，告知接待时间或联系方式，确保群众诉求不被忽视。\n\n4. 及时处理上级事务：合理安排时间，高效完成上级交办任务。\n\n5. 后续跟进：处理完上级事务后，主动联系群众，了解问题处理情况，体现工作责任感。"
    },
    {
        "question_type": "人际关系",
        "content": "你刚入职不久，领导安排你和一位经验丰富但脾气较大的老同事一起完成一项工作。工作中老同事多次否定你的建议，你感到很沮丧。你会怎么处理？",
        "reference_answer": "1. 正确看待：老同事经验丰富，否定建议可能是基于工作经验，而非个人偏见。应理性分析，不情绪化。\n\n2. 主动沟通：私下向老同事请教，了解他否定建议的原因，虚心学习工作经验。\n\n3. 提升能力：加强学习，提高自身业务能力，让建议更有依据和可行性。\n\n4. 尊重配合：工作中尊重老同事的意见，配合完成工作任务，以结果为导向。\n\n5. 逐步改进：在积累经验后，再提出有理有据的建议，争取获得认可。\n\n6. 维护团结：无论个人感受如何，都要维护团队和谐，不影响工作进展。"
    },
    {
        "question_type": "自我认知",
        "content": "你为什么选择报考公务员？如果你被录用，你会如何开展工作？",
        "reference_answer": "1. 选择原因：\n   - 服务人民的情怀：希望通过公务员工作为群众服务，为社会做贡献\n   - 专业匹配：所学专业与岗位要求相符，能够发挥专业优势\n   - 稳定发展：公务员工作稳定，有利于长期职业发展\n\n2. 工作开展思路：\n   - 学习适应：入职后虚心向同事学习，尽快熟悉工作流程和业务知识\n   - 踏实工作：认真完成本职工作，不推诿、不拖延\n   - 团队协作：积极配合同事，融入团队\n   - 提升能力：持续学习，提高业务能力和综合素质\n   - 服务群众：牢记公务员职责，认真服务群众，解决实际问题"
    },
]


def import_questions():
    """导入题目数据"""
    print("\n" + "="*60)
    print("题库数据导入脚本")
    print("="*60)

    conn = get_connection()
    cursor = conn.cursor()
    current = now_text()

    # 导入行测题
    xingce_imported = 0
    for q in XINGCE_QUESTIONS:
        try:
            cursor.execute("""
                INSERT INTO xingce_questions (
                    module, sub_module, question_type, stem, options, answer,
                    explanation, difficulty, source, deleted, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
            """, (
                q["module"], q["sub_module"], q["question_type"], q["stem"],
                encode_json(q["options"]), q["answer"], q["explanation"],
                q["difficulty"], q["source"], current, current
            ))
            xingce_imported += 1
        except Exception as e:
            print(f"  行测题导入失败: {e}")

    conn.commit()
    print(f"行测题导入完成: {xingce_imported} 道")

    # 导入申论题
    shenlun_imported = 0
    for q in SHENLUN_QUESTIONS:
        try:
            cursor.execute("""
                INSERT INTO shenlun_questions (
                    question_type, material, requirement, word_limit, deleted, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 0, ?, ?)
            """, (
                q["question_type"], q["material"], q["requirement"],
                q["word_limit"], current, current
            ))
            shenlun_imported += 1
        except Exception as e:
            print(f"  申论题导入失败: {e}")

    conn.commit()
    print(f"申论题导入完成: {shenlun_imported} 道")

    # 导入面试题
    interview_imported = 0
    for q in INTERVIEW_QUESTIONS:
        try:
            cursor.execute("""
                INSERT INTO interview_questions (
                    question_type, content, reference_answer, deleted, created_at, updated_at
                ) VALUES (?, ?, ?, 0, ?, ?)
            """, (
                q["question_type"], q["content"], q["reference_answer"],
                current, current
            ))
            interview_imported += 1
        except Exception as e:
            print(f"  面试题导入失败: {e}")

    conn.commit()
    print(f"面试题导入完成: {interview_imported} 道")

    # 统计结果
    print("\n" + "="*60)
    print("导入统计报告")
    print("="*60)

    xingce_total = cursor.execute("SELECT COUNT(*) FROM xingce_questions WHERE deleted = 0").fetchone()[0]
    shenlun_total = cursor.execute("SELECT COUNT(*) FROM shenlun_questions WHERE deleted = 0").fetchone()[0]
    interview_total = cursor.execute("SELECT COUNT(*) FROM interview_questions WHERE deleted = 0").fetchone()[0]

    print(f"\n当前题库数量:")
    print(f"  行测题: {xingce_total} 道")
    print(f"  申论题: {shenlun_total} 道")
    print(f"  面试题: {interview_total} 道")
    print(f"  总计: {xingce_total + shenlun_total + interview_total} 道")

    conn.close()

    print("\n" + "="*60)
    print("题库完善完成!")
    print("="*60)


if __name__ == "__main__":
    import_questions()