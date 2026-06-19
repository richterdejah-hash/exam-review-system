# 接口设计

## 一、接口规范

接口统一前缀：

```text
/api/v1
```

统一返回结构：

```json
{
  "code": 200,
  "message": "success",
  "data": {}
}
```

分页返回结构：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "pageNum": 1,
    "pageSize": 10,
    "total": 100,
    "records": []
  }
}
```

错误返回结构：

```json
{
  "code": 400,
  "message": "参数错误",
  "data": null
}
```

除 `/api/v1/health`、`/api/v1/auth/login`、`/api/v1/auth/register` 外，业务接口默认需要登录态：

```http
Authorization: Bearer <token>
```

## 二、认证与登录接口

### 1. 注册

```http
POST /api/v1/auth/register
```

请求示例：

```json
{
  "username": "本地用户",
  "email": "user@example.com",
  "password": "123456"
}
```

### 2. 登录

```http
POST /api/v1/auth/login
```

请求示例：

```json
{
  "account": "admin@example.com",
  "password": "admin123456"
}
```

返回示例：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "token": "session-token",
    "user": {
      "id": 1,
      "username": "本地管理员",
      "email": "admin@example.com",
      "role": "admin"
    }
  }
}
```

### 3. 当前登录用户

```http
GET /api/v1/auth/me
```

### 4. 退出登录

```http
POST /api/v1/auth/logout
```

### 5. 管理员用户列表

```http
GET /api/v1/admin/users
```

说明：仅 `role=admin` 用户可访问，普通用户返回 403。

## 三、用户与备考档案接口

### 1. 获取当前用户档案

```http
GET /api/v1/user/profile
```

返回示例：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "targetExam": "省考",
    "targetRegion": "山东",
    "currentStage": "强化刷题",
    "dailyStudyMinutes": 180,
    "currentXingceLevel": "中等",
    "currentShenlunLevel": "薄弱",
    "needProfessionalSubject": false,
    "enteredInterview": false
  }
}
```

### 2. 保存备考档案

```http
PUT /api/v1/user/profile
```

请求示例：

```json
{
  "targetExam": "省考",
  "targetRegion": "山东",
  "targetPositionDirection": "综合管理",
  "currentStage": "强化刷题",
  "dailyStudyMinutes": 180,
  "currentXingceLevel": "中等",
  "currentShenlunLevel": "薄弱",
  "needProfessionalSubject": false,
  "enteredInterview": false
}
```

### 3. 获取个人能力画像

```http
GET /api/v1/user/ability-profile
```

## 四、岗位与公告接口

### 1. 岗位列表

```http
GET /api/v1/positions?pageNum=1&pageSize=10&examName=省考
```

### 2. 新增岗位

```http
POST /api/v1/positions
```

请求示例：

```json
{
  "examName": "2026 山东省考",
  "recruitUnit": "某市人民政府办公室",
  "positionName": "综合管理岗",
  "recruitCount": 2,
  "educationRequirement": "本科及以上",
  "majorRequirement": "不限",
  "politicalRequirement": "不限",
  "grassrootsRequirement": "不限",
  "freshGraduateOnly": false,
  "needProfessionalSubject": false,
  "previousInterviewScore": 70.5,
  "previousCompetitionRatio": "80:1"
}
```

### 3. 修改岗位

```http
PUT /api/v1/positions/{id}
```

### 4. 删除岗位

```http
DELETE /api/v1/positions/{id}
```

### 5. 岗位匹配分析

```http
POST /api/v1/positions/{id}/analyze
```

返回示例：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "matchResult": "稳",
    "matchReason": "学历和专业条件符合，竞争比中等，适合作为主攻岗位。"
  }
}
```

### 6. 公告节点列表

```http
GET /api/v1/announcements?pageNum=1&pageSize=10
```

### 7. 新增公告节点

```http
POST /api/v1/announcements
```

### 8. 公告倒计时提醒

```http
GET /api/v1/announcements/reminders?futureDays=30
```

返回示例：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "today": "2026-06-12",
    "futureDays": 30,
    "records": [
      {
        "announcementId": 1,
        "examName": "2026 山东省考",
        "eventName": "报名截止",
        "eventDate": "2026-07-02",
        "daysLeft": 20,
        "level": "normal",
        "announcementUrl": "https://example.com/announcement"
      }
    ]
  }
}
```

## 五、行测训练接口

### 1. 行测题目列表

```http
GET /api/v1/xingce/questions?module=判断推理&subModule=图形推理&pageNum=1&pageSize=10
```

### 2. 提交行测作答

```http
POST /api/v1/xingce/practice-records
```

请求示例：

```json
{
  "questionId": 1,
  "userAnswer": "C",
  "timeSpentSeconds": 55,
  "practiceMode": "专项"
}
```

返回示例：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "isCorrect": false,
    "answer": "B",
    "explanation": "本题考查黑白叠加规律。"
  }
}
```

### 3. 新增错题复盘

```http
POST /api/v1/xingce/error-reviews
```

请求示例：

```json
{
  "questionId": 1,
  "errorReason": "规律类型判断错",
  "errorDetail": "误以为是位置规律，实际是黑白叠加。"
}
```

### 4. 获取错题本

```http
GET /api/v1/xingce/error-reviews?reviewStatus=待复盘&pageNum=1&pageSize=10
```

### 5. AI 行测讲题

```http
POST /api/v1/xingce/questions/{id}/ai-explain
```

返回示例：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "explanation": "这道题建议先看整体构图，再判断是否存在叠加关系。",
    "errorReasonSuggestion": "规律方向判断不稳"
  }
}
```

## 六、申论训练接口

### 1. 申论题目列表

```http
GET /api/v1/shenlun/questions?questionType=归纳概括题&pageNum=1&pageSize=10
```

### 2. 提交申论答案

```http
POST /api/v1/shenlun/answers
```

请求示例：

```json
{
  "questionId": 1,
  "answerContent": "材料反映的问题主要包括基层执行压力较大、群众参与不足、数字化工具使用不充分。"
}
```

### 3. AI 批改申论答案

```http
POST /api/v1/shenlun/answers/{id}/ai-review
```

返回示例：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "scoreRange": "18-22分",
    "mainProblem": "要点提取不够完整，部分表达偏口语化。",
    "missingPoints": [
      "基层执行压力",
      "群众参与不足"
    ],
    "logicAdvice": "建议按照问题、原因、对策三层展开。",
    "optimizedAnswer": "优化后的答案内容"
  }
}
```

### 4. 申论作答历史

```http
GET /api/v1/shenlun/answers?pageNum=1&pageSize=10
```

## 七、申论素材库接口

### 1. 素材列表

```http
GET /api/v1/materials?theme=基层治理&pageNum=1&pageSize=10
```

### 2. 新增素材

```http
POST /api/v1/materials
```

请求示例：

```json
{
  "title": "数字化赋能基层治理",
  "theme": "基层治理",
  "background": "基层治理面临任务重、资源少、数据分散等问题。",
  "caseDetail": "某地通过网格化平台整合群众诉求。",
  "usefulExpressions": "让数据多跑路，让群众少跑腿。",
  "applicableQuestionTypes": ["综合分析题", "大作文"],
  "essayAngles": "可用于论证数字政府和基层治理现代化。",
  "source": "个人整理",
  "favorite": true
}
```

### 3. 修改素材

```http
PUT /api/v1/materials/{id}
```

### 4. 删除素材

```http
DELETE /api/v1/materials/{id}
```

### 5. 收藏或取消收藏

```http
PATCH /api/v1/materials/{id}/favorite
```

## 八、时政热点接口

### 1. 热点列表

```http
GET /api/v1/politics-hotspots?category=基层治理&pageNum=1&pageSize=10
```

### 2. AI 生成热点解读

```http
POST /api/v1/politics-hotspots/ai-interpret
```

请求示例：

```json
{
  "title": "数字中国建设",
  "sourceText": "待解读的政策或新闻摘要"
}
```

## 九、模考与成绩分析接口

### 1. 新增模考记录

```http
POST /api/v1/mock-exams
```

### 2. 模考列表

```http
GET /api/v1/mock-exams?pageNum=1&pageSize=10
```

### 3. 模考分析报告

```http
GET /api/v1/mock-exams/{id}/report
```

### 4. 生成 AI 复盘建议

```http
POST /api/v1/mock-exams/{id}/ai-review
```

## 十、面试训练接口

### 1. 面试题目列表

```http
GET /api/v1/interview/questions?questionType=综合分析题&pageNum=1&pageSize=10
```

### 2. 提交面试模拟作答

```http
POST /api/v1/interview/practice-records
```

请求示例：

```json
{
  "questionId": 1,
  "answerText": "我认为应该从思想认识、制度建设和执行监督三个方面解决问题。",
  "durationSeconds": 180
}
```

### 3. AI 面试评分

```http
POST /api/v1/interview/practice-records/{id}/ai-review
```

返回示例：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "scoreRange": "75-80分",
    "mainProblem": "结构较清楚，但内容略空泛。",
    "improvementAdvice": "建议加入具体执行措施和群众视角。",
    "optimizedAnswer": "优化后的面试答案"
  }
}
```

## 十一、专业科目接口

### 1. 专业科目题目列表

```http
GET /api/v1/professional/questions?subject=行政执法&pageNum=1&pageSize=10
```

### 2. 新增专业题

```http
POST /api/v1/professional/questions
```

### 3. 提交专业科目作答

```http
POST /api/v1/professional/practice-records
```

### 4. 专业科目速记卡

```http
GET /api/v1/professional/notes?pageNum=1&pageSize=10
POST /api/v1/professional/notes
```

### 5. AI 专业科目讲解

```http
POST /api/v1/professional/questions/{id}/ai-explain
```

## 十二、学习计划与复盘接口

### 1. 获取每日计划

```http
GET /api/v1/study-plans/today
```

### 2. 生成 AI 每日计划

```http
POST /api/v1/study-plans/ai-generate
```

返回示例：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "planDate": "2026-06-11",
    "tasks": [
      "图推专项 20 题",
      "逻辑判断 10 题",
      "资料分析 10 题",
      "申论素材 1 条"
    ],
    "aiSuggestion": "今天重点提升图推稳定性，先练构图法，再复盘黑白叠加错题。"
  }
}
```

### 3. 更新计划完成状态

```http
PATCH /api/v1/study-plans/{id}/status
```

### 4. 提交学习复盘

```http
POST /api/v1/study-reviews
```

### 5. 获取周复盘

```http
GET /api/v1/study-reviews/weekly
```

## 十三、AI 智能教练接口

### 1. 获取 AI 今日建议

```http
GET /api/v1/ai-coach/today-advice
```

### 2. AI 通用对话

```http
POST /api/v1/ai-coach/chat
```

请求示例：

```json
{
  "scene": "学习教练",
  "message": "我最近图推总是错，今天应该怎么练？"
}
```

返回示例：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "reply": "你最近图推错题偏多，但不是完全不会，主要是规律方向判断不稳。今天建议先练 10 道构图法识别，再练 10 道黑白叠加。"
  }
}
```

## 十四、系统接口

### 1. 导出当前用户系统数据

```http
GET /api/v1/system/export
```

说明：

1. 只导出当前登录用户的个人数据。
2. 行测、申论、面试公共题库会作为公共参考数据导出。
3. AI 日志只导出当前用户的摘要，不导出完整密钥。

返回示例：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "exportedAt": "2026-06-12 10:00:00",
    "database": "SQLite",
    "user": {
      "id": 1,
      "username": "本地管理员",
      "email": "admin@example.com",
      "role": "admin"
    },
    "tables": {},
    "aiCallLogsSummary": [],
    "notice": "导出结果不包含 DeepSeek API Key，也不导出 AI 调用的完整请求和响应正文。"
  }
}
```

## 十五、安全与校验要求

1. 所有新增、修改接口必须做参数校验。
2. 用户只能访问自己的档案、岗位、训练记录、素材和复盘数据。
3. 后端不得返回真实密钥、Token、完整手机号等敏感信息。
4. AI 调用失败时返回友好提示，不能把完整堆栈暴露给前端。
5. DeepSeek API Key 只能从环境变量读取，例如 `DEEPSEEK_API_KEY`。
6. 未配置 DeepSeek API Key 时，后端允许使用本地规则化建议兜底，保证个人学习流程不中断。
7. 分页参数需要限制最大 `pageSize`，防止一次查询过多数据。
8. 删除操作默认使用逻辑删除。
