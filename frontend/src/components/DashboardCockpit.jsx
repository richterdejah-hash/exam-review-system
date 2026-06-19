import React, { useMemo, useState } from "react";
import {
  ArrowRight,
  Bot,
  CalendarClock,
  CheckCircle2,
  ChevronRight,
  ClipboardList,
  FileText,
  Gauge,
  PlayCircle,
  RefreshCw,
  Target,
  Timer,
  Trophy,
} from "../icons.jsx";
import { api } from "../api";

const roadmap = [
  { key: "positions", label: "选岗", desc: "岗位匹配与筛选", icon: Target },
  { key: "dashboard", label: "计划", desc: "今日任务制定", icon: CalendarClock },
  { key: "xingce", label: "行测", desc: "专项突破训练", icon: Gauge },
  { key: "shenlun", label: "申论", desc: "材料分析与写作", icon: FileText },
  { key: "mocks", label: "模考", desc: "全真模拟演练", icon: Trophy },
  { key: "interview", label: "面试", desc: "结构化面试训练", icon: ClipboardList },
];

function clamp(value) {
  return Math.max(0, Math.min(100, Number(value) || 0));
}

function buildRecentRecords(state) {
  const xingce = (state.xingceRecords || []).slice(0, 4).map((item) => ({
    id: `xingce-${item.id}`,
    time: item.practiced_at || item.created_at || "-",
    type: "行测训练",
    content: item.module || item.sub_module || `题目 #${item.question_id}`,
    result: item.is_correct ? "正确" : "待复盘",
    action: "查看解析",
  }));
  const shenlun = (state.shenlunAnswers || []).slice(0, 3).map((item) => ({
    id: `shenlun-${item.id}`,
    time: item.submitted_at || item.created_at || "-",
    type: "申论批改",
    content: `申论作答 ${item.word_count || 0} 字`,
    result: item.score_range || "待批改",
    action: "查看批改",
  }));
  const mocks = (state.mocks || []).slice(0, 3).map((item) => ({
    id: `mock-${item.id}`,
    time: item.finished_at || item.started_at || item.created_at || "-",
    type: "模考复盘",
    content: item.exam_name,
    result: item.total_estimated_score ? `${item.total_estimated_score} 分` : "已记录",
    action: "查看报告",
  }));
  return [...xingce, ...shenlun, ...mocks].slice(0, 6);
}

function buildWeakTasks(state) {
  const weakModules = state.ability?.xingceWeakModules || [];
  const fallback = ["资料分析 · 综合分析", "判断推理 · 图形推理", "申论 · 综合分析题"];
  return (weakModules.length ? weakModules : fallback).slice(0, 4).map((title, index) => ({
    title,
    module: title.includes("申论") ? "申论批改" : "行测训练",
    progress: [42, 48, 55, 50][index] || 45,
    time: index === 0 ? "45min" : "30min",
    status: index < 2 ? "薄弱" : "补强",
  }));
}

function buildPendingTasks(state) {
  const reviews = (state.errors || []).slice(0, 2).map((item) => ({
    title: item.error_reason || `错题 #${item.question_id}`,
    module: "错题复盘",
    progress: 0,
    time: item.next_review_date || "今天",
    status: item.review_status || "待复盘",
  }));
  const shenlun = (state.shenlunAnswers || []).filter((item) => !item.ai_review).slice(0, 1).map((item) => ({
    title: `申论答案 #${item.id}`,
    module: "申论批改",
    progress: 20,
    time: "待评分",
    status: "待批改",
  }));
  return [...reviews, ...shenlun, {
    title: "2026省考模考复盘",
    module: "模考复盘",
    progress: 36,
    time: "本周",
    status: "待复盘",
  }].slice(0, 4);
}

function DashboardCockpit({ state, setState, setActive, runAction }) {
  const planTasks = state.plan?.tasks || [];
  const completed = planTasks.filter((task) => task.done).length;
  const planPercent = planTasks.length ? Math.round((completed / planTasks.length) * 100) : 0;
  const reminders = state.announcementReminders || [];
  const weakTasks = useMemo(() => buildWeakTasks(state), [state]);
  const pendingTasks = useMemo(() => buildPendingTasks(state), [state]);
  const records = useMemo(() => buildRecentRecords(state), [state]);
  const [selectedTask, setSelectedTask] = useState(() => ({
    title: planTasks[0]?.title || "资料分析专项突破",
    module: planTasks[0]?.module || "行测训练",
    progress: 60,
    time: "40min",
    status: "进行中",
  }));

  async function toggleTask(index, checked) {
    const nextTasks = planTasks.map((task, taskIndex) => (
      taskIndex === index ? { ...task, done: checked } : task
    ));
    const completionStatus = nextTasks.every((task) => task.done) ? "已完成" : nextTasks.some((task) => task.done) ? "进行中" : "未开始";
    setState((prev) => ({
      ...prev,
      plan: { ...prev.plan, tasks: nextTasks, completion_status: completionStatus },
    }));
    if (state.plan?.id) {
      await runAction(
        () => api.updatePlanStatus(state.plan.id, { completionStatus, tasks: nextTasks }),
        "计划状态已同步",
      );
    }
  }

  const todayTasks = planTasks.length ? planTasks : [
    { title: "资料分析专项 20 题", module: "行测", done: false },
    { title: "申论归纳概括练习", module: "申论", done: false },
    { title: "错题复盘 20 分钟", module: "复盘", done: false },
  ];

  return (
    <section className="cockpit">
      <section className="roadmap-panel">
        <div className="section-title">
          <div>
            <h2>上岸路线图</h2>
            <p>选岗到面试的全流程进度，一屏盯住今天该推进的环节。</p>
          </div>
          <button className="icon-text-button" onClick={() => setActive("profile")}>
            路线设置 <ChevronRight size={16} />
          </button>
        </div>
        <div className="roadmap">
          {roadmap.map((stage, index) => {
            const Icon = stage.icon;
            const active = index === 1;
            const done = index === 0;
            const progress = [100, planPercent, state.dashboard.xingceAccuracy || 68, 52, 36, state.profile.entered_interview ? 18 : 0][index];
            return (
              <button
                key={stage.key}
                className={`roadmap-step ${active ? "active" : ""} ${done ? "done" : ""}`}
                onClick={() => setActive(stage.key)}
              >
                <span className="step-index">{done ? <CheckCircle2 size={17} /> : index + 1}</span>
                <Icon size={22} />
                <strong>{stage.label}</strong>
                <small>{stage.desc}</small>
                <i><span style={{ width: `${clamp(progress)}%` }} /></i>
              </button>
            );
          })}
        </div>
      </section>

      <section className="task-board">
        <TaskLane title="今日必做" meta={`完成 ${completed}/${todayTasks.length}`}>
          {todayTasks.map((task, index) => (
            <TaskRow
              key={`${task.title}-${index}`}
              task={{ ...task, progress: task.done ? 100 : 60, time: index === 0 ? "45min" : "30min", status: task.done ? "已完成" : "进行中" }}
              checked={!!task.done}
              onCheck={(checked) => toggleTask(index, checked)}
              onSelect={setSelectedTask}
            />
          ))}
        </TaskLane>

        <TaskLane title="薄弱补强" meta={`${weakTasks.length} 项`}>
          {weakTasks.map((task) => (
            <TaskRow key={task.title} task={task} onSelect={setSelectedTask} />
          ))}
        </TaskLane>

        <TaskLane title="待复盘" meta={`${pendingTasks.length} 项`}>
          {pendingTasks.map((task) => (
            <TaskRow key={`${task.module}-${task.title}`} task={task} onSelect={setSelectedTask} />
          ))}
        </TaskLane>
      </section>

      <aside className="cockpit-rail">
        <DetailPanel task={selectedTask} setActive={setActive} />
        <CoachPanel state={state} runAction={runAction} setActive={setActive} />
        <ReminderPanel reminders={reminders} setActive={setActive} />
      </aside>

      <section className="cockpit-bottom">
        <section className="cockpit-card ability-card">
          <div className="section-title compact">
            <h2>能力雷达</h2>
            <button className="icon-button" onClick={() => setActive("visualization")} aria-label="查看数据看板">
              <ArrowRight size={16} />
            </button>
          </div>
          <div className="ability-grid">
            <MiniRadar />
            <div className="module-bars">
              <Progress label="言语理解" value={72} />
              <Progress label="数量关系" value={68} />
              <Progress label="判断推理" value={64} />
              <Progress label="资料分析" value={42} tone="danger" />
              <Progress label="常识判断" value={71} />
            </div>
          </div>
        </section>

        <section className="cockpit-card records-card">
          <div className="section-title compact">
            <div>
              <h2>最近记录</h2>
              <p>训练、批改和模考的最新进展</p>
            </div>
            <div className="table-tools">
              <button>全部类型</button>
              <button>近7天</button>
              <button onClick={() => setActive("visualization")}>更多</button>
            </div>
          </div>
          <div className="cockpit-table">
            <div className="table-head">
              <span>时间</span>
              <span>类型</span>
              <span>内容</span>
              <span>结果</span>
              <span>操作</span>
            </div>
            {(records.length ? records : [
              { id: "empty-1", time: state.dashboard.today, type: "学习计划", content: "今日计划已生成", result: `${planPercent}%`, action: "查看" },
            ]).map((record) => (
              <button className="table-row" key={record.id} onClick={() => setActive("visualization")}>
                <span>{record.time}</span>
                <span>{record.type}</span>
                <strong>{record.content}</strong>
                <em>{record.result}</em>
                <span>{record.action}</span>
              </button>
            ))}
          </div>
        </section>
      </section>
    </section>
  );
}

function TaskLane({ title, meta, children }) {
  return (
    <section className="task-lane">
      <header>
        <h3>{title}</h3>
        <span>{meta}</span>
      </header>
      <div className="lane-add">添加任务</div>
      <div className="lane-list">{children}</div>
    </section>
  );
}

function TaskRow({ task, checked, onCheck, onSelect }) {
  return (
    <article className="lane-task" onClick={() => onSelect(task)}>
      <input
        type="checkbox"
        checked={checked || false}
        onChange={(event) => {
          event.stopPropagation();
          onCheck?.(event.target.checked);
        }}
        onClick={(event) => event.stopPropagation()}
      />
      <div>
        <strong>{task.title}</strong>
        <span>{task.module}</span>
      </div>
      <small>{task.time}</small>
      <i><span style={{ width: `${clamp(task.progress)}%` }} /></i>
      <button type="button">继续</button>
    </article>
  );
}

function DetailPanel({ task, setActive }) {
  return (
    <section className="rail-card detail-card">
      <div className="section-title compact">
        <div>
          <span className="chip blue">{task.module}</span>
          <h2>{task.title}</h2>
        </div>
      </div>
      <dl className="detail-list">
        <div><dt>任务来源</dt><dd>今日分舱</dd></div>
        <div><dt>预计时长</dt><dd>{task.time}</dd></div>
        <div><dt>任务状态</dt><dd><span className="status-select">{task.status || "进行中"}</span></dd></div>
      </dl>
      <div className="detail-progress">
        <span>进度</span>
        <strong>{clamp(task.progress)}%</strong>
        <i><span style={{ width: `${clamp(task.progress)}%` }} /></i>
      </div>
      <div className="detail-actions">
        <button className="primary-button" onClick={() => setActive(task.module?.includes("申论") ? "shenlun" : "xingce")}>
          <PlayCircle size={16} /> 继续练习
        </button>
        <button className="ghost-button" onClick={() => setActive("knowledge")}>查看题目</button>
      </div>
    </section>
  );
}

function CoachPanel({ state, runAction, setActive }) {
  return (
    <section className="rail-card coach-panel">
      <div className="section-title compact">
        <h2>AI教练建议</h2>
        <button className="mini-link" onClick={() => runAction(api.generatePlan, "已重新生成今日计划")}>
          <RefreshCw size={13} /> 重新生成 AI 计划
        </button>
      </div>
      <div className="coach-advice">
        <Bot size={20} />
        <p>{state.ability?.prioritySuggestions || state.plan?.ai_suggestion || "建议先完成资料分析专项，再做申论归纳概括复盘。"}</p>
      </div>
      <button className="primary-button full" onClick={() => setActive("coach")}>问 AI 教练</button>
    </section>
  );
}

function ReminderPanel({ reminders, setActive }) {
  return (
    <section className="rail-card">
      <div className="section-title compact">
        <h2>近期公告提醒</h2>
        <button className="mini-link" onClick={() => setActive("announcements")}>更多</button>
      </div>
      <div className="reminder-list">
        {(reminders.length ? reminders : [
          { announcementId: 1, eventName: "报名时间", examName: "2026省考", eventDate: "待同步", daysLeft: 12, level: "soon" },
        ]).slice(0, 4).map((item) => (
          <button className={`reminder-row ${item.level}`} key={`${item.announcementId}-${item.eventName}`} onClick={() => setActive("announcements")}>
            <span>{item.eventName}</span>
            <strong>{item.examName}</strong>
            <em>{item.daysLeft === 0 ? "今天" : `${item.daysLeft}天`}</em>
          </button>
        ))}
      </div>
    </section>
  );
}

function Progress({ label, value, tone = "normal" }) {
  return (
    <div className="progress-row">
      <div>
        <span>{label}</span>
        <strong>{value}%</strong>
      </div>
      <div className="progress-track">
        <i className={tone} style={{ width: `${clamp(value)}%` }} />
      </div>
    </div>
  );
}

function MiniRadar() {
  return (
    <div className="mini-radar" aria-label="能力雷达图">
      <svg viewBox="0 0 180 180" role="img">
        <polygon points="90,18 158,67 132,148 48,148 22,67" className="radar-grid" />
        <polygon points="90,42 134,74 118,128 58,132 42,74" className="radar-fill" />
        <polyline points="90,18 90,42" />
        <polyline points="158,67 134,74" />
        <polyline points="132,148 118,128" />
        <polyline points="48,148 58,132" />
        <polyline points="22,67 42,74" />
      </svg>
      <span>我的水平</span>
    </div>
  );
}

export default DashboardCockpit;
