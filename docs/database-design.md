# 数据库设计

## 一、设计原则

本设计面向 MVP 阶段，优先保证业务闭环完整、字段清晰、后续可扩展。

数据库默认使用 SQLite，字段类型尽量保持与 MySQL 兼容，后期迁移时可通过迁移脚本调整自增主键、索引和时间字段类型。

通用字段建议：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 主键，自增 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |
| deleted | INTEGER | 逻辑删除标记，0 未删除，1 已删除 |

## 二、用户与备考档案

### 1. users 用户表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 用户 ID |
| username | VARCHAR(64) | 用户名 |
| email | VARCHAR(128) | 邮箱，唯一 |
| password_hash | VARCHAR(255) | 密码哈希 |
| role | VARCHAR(32) | 角色：admin / user |
| is_active | INTEGER | 是否启用 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

说明：当前已支持登录注册和多用户隔离，默认本地管理员可通过环境变量 `DEFAULT_USER_EMAIL`、`DEFAULT_USER_PASSWORD` 配置。

### 2. auth_sessions 登录会话表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 会话 ID |
| user_id | INTEGER | 用户 ID |
| token_hash | VARCHAR(255) | Token 哈希，不保存明文 Token |
| expires_at | DATETIME | 过期时间 |
| created_at | DATETIME | 创建时间 |
| last_used_at | DATETIME | 最近使用时间 |

### 3. user_profiles 用户备考档案表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 档案 ID |
| user_id | INTEGER | 用户 ID |
| target_exam | VARCHAR(64) | 目标考试：国考 / 省考 / 事业单位 / 选调生 |
| target_region | VARCHAR(128) | 目标地区 |
| target_position_direction | VARCHAR(128) | 目标岗位方向 |
| current_stage | VARCHAR(64) | 当前阶段 |
| daily_study_minutes | INTEGER | 每日可学习分钟数 |
| current_xingce_level | VARCHAR(64) | 当前行测水平 |
| current_shenlun_level | VARCHAR(64) | 当前申论水平 |
| need_professional_subject | INTEGER | 是否需要专业科目 |
| entered_interview | INTEGER | 是否已经进面 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

### 4. ability_profiles 个人能力画像表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 画像 ID |
| user_id | INTEGER | 用户 ID |
| xingce_weak_modules | TEXT | 行测薄弱模块，JSON 字符串 |
| shenlun_weak_types | TEXT | 申论薄弱题型，JSON 字符串 |
| politics_material_status | VARCHAR(64) | 时政积累情况 |
| interview_expression_level | VARCHAR(64) | 面试表达能力 |
| mock_stability | VARCHAR(64) | 模考稳定性 |
| common_error_tags | TEXT | 错题高发区，JSON 字符串 |
| priority_suggestions | TEXT | 优先补强建议 |
| generated_at | DATETIME | 画像生成时间 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

## 三、岗位与公告管理

### 1. positions 岗位表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 岗位 ID |
| user_id | INTEGER | 用户 ID |
| exam_name | VARCHAR(128) | 考试名称 |
| recruit_unit | VARCHAR(128) | 招录单位 |
| position_name | VARCHAR(128) | 岗位名称 |
| recruit_count | INTEGER | 招录人数 |
| education_requirement | VARCHAR(128) | 学历要求 |
| major_requirement | VARCHAR(255) | 专业要求 |
| political_requirement | VARCHAR(128) | 政治面貌要求 |
| grassroots_requirement | VARCHAR(128) | 基层经历要求 |
| fresh_graduate_only | INTEGER | 是否限应届 |
| need_professional_subject | INTEGER | 是否需要专业科目 |
| previous_interview_score | DECIMAL(6,2) | 历年进面分数 |
| previous_competition_ratio | VARCHAR(64) | 历年竞争比 |
| match_result | VARCHAR(64) | 匹配结果：冲 / 稳 / 保底 / 不推荐 |
| match_reason | TEXT | 匹配原因 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |
| deleted | INTEGER | 逻辑删除 |

### 2. announcements 公告节点表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 公告 ID |
| user_id | INTEGER | 用户 ID |
| exam_name | VARCHAR(128) | 考试名称 |
| announcement_url | VARCHAR(512) | 公告链接 |
| announcement_date | DATE | 公告发布时间 |
| registration_start | DATETIME | 报名开始时间 |
| registration_end | DATETIME | 报名结束时间 |
| payment_deadline | DATETIME | 缴费截止时间 |
| admission_ticket_date | DATE | 准考证打印时间 |
| written_exam_date | DATE | 笔试时间 |
| score_release_date | DATE | 成绩公布时间 |
| interview_date | DATE | 面试时间 |
| reminder_enabled | INTEGER | 是否开启提醒 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |
| deleted | INTEGER | 逻辑删除 |

## 四、行测训练

### 1. xingce_questions 行测题目表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 题目 ID |
| module | VARCHAR(64) | 模块：常识判断 / 言语理解 / 数量关系 / 判断推理 / 资料分析 |
| sub_module | VARCHAR(64) | 子模块，如图形推理、逻辑判断 |
| question_type | VARCHAR(64) | 题型 |
| stem | TEXT | 题干 |
| options | TEXT | 选项，JSON 字符串 |
| answer | VARCHAR(32) | 正确答案 |
| explanation | TEXT | 解析 |
| difficulty | VARCHAR(32) | 难度 |
| source | VARCHAR(255) | 来源 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |
| deleted | INTEGER | 逻辑删除 |

### 2. xingce_practice_records 行测练习记录表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 记录 ID |
| user_id | INTEGER | 用户 ID |
| question_id | INTEGER | 题目 ID |
| user_answer | VARCHAR(32) | 用户答案 |
| is_correct | INTEGER | 是否正确 |
| time_spent_seconds | INTEGER | 耗时秒数 |
| practice_mode | VARCHAR(64) | 练习模式：专项 / 每日 / 模考 |
| practiced_at | DATETIME | 作答时间 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

### 3. xingce_error_reviews 行测错题复盘表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 复盘 ID |
| user_id | INTEGER | 用户 ID |
| question_id | INTEGER | 题目 ID |
| error_reason | VARCHAR(128) | 错因类型 |
| error_detail | TEXT | 错因说明 |
| ai_explanation | TEXT | AI 讲解 |
| review_status | VARCHAR(32) | 状态：待复盘 / 已复盘 / 已掌握 |
| next_review_date | DATE | 下次复盘日期 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

错因类型建议：

1. 方向看错
2. 规律类型判断错
3. 特殊元素没抓住
4. 数错点线面
5. 被干扰项带偏
6. 时间压力下乱选
7. 知识点不熟

## 五、申论训练

### 1. shenlun_questions 申论题目表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 题目 ID |
| question_type | VARCHAR(64) | 题型 |
| material | TEXT | 材料 |
| requirement | TEXT | 作答要求 |
| word_limit | INTEGER | 字数限制 |
| reference_answer | TEXT | 参考答案 |
| scoring_points | TEXT | 得分点，JSON 字符串 |
| source | VARCHAR(255) | 来源 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |
| deleted | INTEGER | 逻辑删除 |

### 2. shenlun_answers 申论作答表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 作答 ID |
| user_id | INTEGER | 用户 ID |
| question_id | INTEGER | 题目 ID |
| answer_content | TEXT | 用户答案 |
| word_count | INTEGER | 字数 |
| submitted_at | DATETIME | 提交时间 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

### 3. shenlun_ai_reviews 申论 AI 批改表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 批改 ID |
| answer_id | INTEGER | 作答 ID |
| score_range | VARCHAR(64) | 预计得分区间 |
| main_problem | TEXT | 核心问题 |
| missing_points | TEXT | 遗漏要点，JSON 字符串 |
| logic_advice | TEXT | 逻辑建议 |
| expression_advice | TEXT | 表达建议 |
| optimized_answer | TEXT | 优化版答案 |
| raw_ai_response | TEXT | AI 原始返回 |
| reviewed_at | DATETIME | 批改时间 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

### 4. shenlun_materials 申论素材库表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 素材 ID |
| user_id | INTEGER | 用户 ID |
| title | VARCHAR(128) | 素材标题 |
| theme | VARCHAR(64) | 所属主题 |
| background | TEXT | 背景说明 |
| case_detail | TEXT | 典型案例 |
| useful_expressions | TEXT | 可用表达 |
| applicable_question_types | TEXT | 适用题型，JSON 字符串 |
| essay_angles | TEXT | 作文可用角度 |
| source | VARCHAR(255) | 来源 |
| favorite | INTEGER | 是否收藏 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |
| deleted | INTEGER | 逻辑删除 |

## 六、时政热点

### politics_hotspots 时政热点表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 热点 ID |
| title | VARCHAR(128) | 热点标题 |
| category | VARCHAR(64) | 分类 |
| plain_explanation | TEXT | 大白话解释 |
| policy_background | TEXT | 政策背景 |
| shenlun_angles | TEXT | 申论可用角度 |
| interview_angles | TEXT | 面试可用角度 |
| essay_points | TEXT | 作文分论点 |
| golden_sentences | TEXT | 金句表达 |
| possible_exam_methods | TEXT | 可能考法 |
| source | VARCHAR(255) | 来源 |
| published_at | DATE | 发布日期 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |
| deleted | INTEGER | 逻辑删除 |

## 七、专业科目

### professional_subject_questions 专业科目题目表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 题目 ID |
| user_id | INTEGER | 用户 ID，0 表示系统公共示例题 |
| subject | VARCHAR(64) | 专业科目 |
| knowledge_point | VARCHAR(128) | 知识点 |
| stem | TEXT | 题干 |
| options | TEXT | 选项，JSON 字符串 |
| answer | VARCHAR(32) | 答案 |
| explanation | TEXT | 解析 |
| difficulty | VARCHAR(32) | 难度 |
| source | VARCHAR(255) | 来源 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |
| deleted | INTEGER | 逻辑删除 |

## 八、模考与成绩分析

### 1. mock_exams 模考记录表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 模考 ID |
| user_id | INTEGER | 用户 ID |
| exam_type | VARCHAR(64) | 模考类型 |
| exam_name | VARCHAR(128) | 模考名称 |
| xingce_estimated_score | DECIMAL(6,2) | 行测估分 |
| shenlun_score_range | VARCHAR(64) | 申论得分区间 |
| total_estimated_score | DECIMAL(6,2) | 总估分 |
| started_at | DATETIME | 开始时间 |
| finished_at | DATETIME | 结束时间 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |
| deleted | INTEGER | 逻辑删除 |

### 2. mock_exam_reports 模考分析报告表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 报告 ID |
| mock_exam_id | INTEGER | 模考 ID |
| module_accuracy | TEXT | 各模块正确率，JSON 字符串 |
| module_time_usage | TEXT | 各模块耗时，JSON 字符串 |
| question_order_analysis | TEXT | 做题顺序分析 |
| error_type_distribution | TEXT | 错题类型分布，JSON 字符串 |
| progress_trend | TEXT | 进步趋势 |
| next_suggestion | TEXT | 下次建议 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

## 九、面试训练

### 1. interview_questions 面试题目表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 题目 ID |
| question_type | VARCHAR(64) | 题型 |
| title | VARCHAR(255) | 题目标题 |
| content | TEXT | 题目内容 |
| reference_points | TEXT | 参考要点 |
| difficulty | VARCHAR(32) | 难度 |
| source | VARCHAR(255) | 来源 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |
| deleted | INTEGER | 逻辑删除 |

### 2. interview_practice_records 面试模拟记录表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 记录 ID |
| user_id | INTEGER | 用户 ID |
| question_id | INTEGER | 面试题 ID |
| answer_text | TEXT | 用户作答文本 |
| duration_seconds | INTEGER | 作答耗时 |
| ai_follow_up_questions | TEXT | AI 追问，JSON 字符串 |
| practiced_at | DATETIME | 练习时间 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

### 3. interview_ai_reviews 面试 AI 评分表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 评分 ID |
| practice_record_id | INTEGER | 面试记录 ID |
| score_range | VARCHAR(64) | 得分区间 |
| structure_score | INTEGER | 结构评分 |
| expression_score | INTEGER | 表达评分 |
| content_score | INTEGER | 内容评分 |
| government_thinking_score | INTEGER | 政府思维评分 |
| main_problem | TEXT | 核心问题 |
| improvement_advice | TEXT | 改进建议 |
| optimized_answer | TEXT | 优化答案 |
| raw_ai_response | TEXT | AI 原始返回 |
| reviewed_at | DATETIME | 评分时间 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

## 十、AI 智能教练

### ai_call_logs AI 调用日志表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 日志 ID |
| user_id | INTEGER | 用户 ID |
| scene | VARCHAR(64) | 场景：行测讲题 / 申论批改 / 面试模拟 / 每日计划 |
| model_name | VARCHAR(64) | 模型名称 |
| prompt_summary | TEXT | 提示词摘要，不保存敏感信息 |
| request_payload | TEXT | 请求体，必要时脱敏 |
| response_payload | TEXT | 响应体 |
| success | INTEGER | 是否成功 |
| error_message | TEXT | 错误信息 |
| latency_ms | INTEGER | 耗时毫秒 |
| created_at | DATETIME | 创建时间 |

## 十一、学习计划与复盘

### 1. study_plans 学习计划表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 计划 ID |
| user_id | INTEGER | 用户 ID |
| plan_date | DATE | 计划日期 |
| plan_type | VARCHAR(32) | 计划类型：每日 / 每周 |
| tasks | TEXT | 任务列表，JSON 字符串 |
| ai_suggestion | TEXT | AI 建议 |
| completion_status | VARCHAR(32) | 状态：未开始 / 进行中 / 已完成 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |
| deleted | INTEGER | 逻辑删除 |

### 2. study_reviews 学习复盘表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER | 复盘 ID |
| user_id | INTEGER | 用户 ID |
| review_date | DATE | 复盘日期 |
| review_type | VARCHAR(32) | 复盘类型：每日 / 每周 / 模考 |
| completed_tasks | TEXT | 已完成任务 |
| problems | TEXT | 暴露问题 |
| adjustments | TEXT | 调整方案 |
| next_focus | TEXT | 下一步重点 |
| ai_summary | TEXT | AI 复盘总结 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |
| deleted | INTEGER | 逻辑删除 |

## 十二、索引建议

MVP 阶段建议优先建立以下索引：

1. `user_exam_profiles.user_id`
2. `positions.user_id`
3. `xingce_practice_records.user_id`
4. `xingce_practice_records.question_id`
5. `xingce_error_reviews.user_id`
6. `shenlun_answers.user_id`
7. `shenlun_ai_reviews.answer_id`
8. `mock_exams.user_id`
9. `study_plans.user_id`
10. `study_plans.plan_date`

后续如果引入大量题库，需要为题目模块、子模块、题型、难度和来源字段增加组合索引。
