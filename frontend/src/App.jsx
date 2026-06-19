import React, { useEffect, useState } from "react";
import {
  Bell,
  BookOpen,
  Bot,
  BriefcaseBusiness,
  CalendarDays,
  ChartNoAxesCombined,
  CheckCircle2,
  ClipboardList,
  Database,
  FilePenLine,
  FileText,
  Gauge,
  GraduationCap,
  Home,
  Library,
  LogOut,
  Mic,
  RefreshCw,
  Search,
  ShieldCheck,
  Target,
  Timer,
  Trophy,
  UserRound,
} from "./icons.jsx";
import { api, clearStoredAuth, fallbackData, getStoredAuth, setStoredAuth } from "./api";
import DashboardCockpit from "./components/DashboardCockpit";
import {
  InterviewRadarChart, InterviewTrendChart,
  DataDashboard
} from "./components/DataVisualization";

const navItems = [
  { key: "dashboard", label: "首页", desc: "学习看板", icon: Home },
  { key: "profile", label: "备考档案", desc: "目标与画像", icon: UserRound },
  { key: "positions", label: "岗位管理", desc: "选岗提醒", icon: BriefcaseBusiness },
  { key: "announcements", label: "公告提醒", desc: "考试节点", icon: Bell },
  { key: "xingce", label: "行测训练", desc: "专项与错题", icon: Gauge },
  { key: "shenlun", label: "申论批改", desc: "答案优化", icon: FilePenLine },
  { key: "materials", label: "素材库", desc: "热点表达", icon: Library },
  { key: "hotspots", label: "时政热点", desc: "政策解读", icon: ShieldCheck },
  { key: "knowledge", label: "知识库", desc: "外部资料", icon: BookOpen },
  { key: "visualization", label: "数据看板", desc: "学习统计", icon: ChartNoAxesCombined },
  { key: "professional", label: "专业科目", desc: "岗位专项", icon: GraduationCap },
  { key: "mocks", label: "模考复盘", desc: "成绩趋势", icon: Trophy },
  { key: "interview", label: "面试训练", desc: "模拟评分", icon: Mic },
  { key: "reviews", label: "学习复盘", desc: "周复盘", icon: CheckCircle2 },
  { key: "coach", label: "AI教练", desc: "每日建议", icon: Bot },
  { key: "import", label: "题库导入", desc: "批量导入", icon: Database },
];

const initialState = {
  online: false,
  loading: true,
  error: "",
  dashboard: fallbackData.dashboard,
  profile: fallbackData.profile,
  plan: fallbackData.plan,
  ability: null,
  positions: [],
  announcements: [],
  announcementReminders: [],
  xingceQuestions: [],
  xingceRecords: [],
  errors: [],
  shenlunQuestions: [],
  shenlunAnswers: [],
  materials: [],
  hotspots: [],
  knowledgeItems: [],
  knowledgeCategories: [],
  professionalQuestions: [],
  professionalRecords: [],
  professionalNotes: [],
  mocks: [],
  interviewQuestions: [],
  interviewRecords: [],
  adminUsers: [],
  weeklyReview: { records: [], summary: "" },
  isAdmin: false,
};

function unwrapPage(data) {
  return data?.records || [];
}

function boolText(value) {
  return value ? "是" : "否";
}

function App() {
  const [active, setActiveState] = useState(() => {
    const hashKey = window.location.hash.replace("#", "");
    return navItems.some((item) => item.key === hashKey) ? hashKey : "dashboard";
  });
  const [auth, setAuth] = useState(() => getStoredAuth());
  const [state, setState] = useState(initialState);
  const [toast, setToast] = useState("");

  function setActive(key) {
    setActiveState(key);
    window.history.replaceState(null, "", `#${key}`);
  }

  async function loadAll() {
    if (!getStoredAuth()?.token) {
      setState((prev) => ({ ...prev, loading: false, online: false, error: "" }));
      return;
    }
    setState((prev) => ({ ...prev, loading: true, error: "" }));
    try {
      await api.health();
      const [
        dashboard,
        profile,
        plan,
        ability,
        positions,
        announcements,
        announcementReminders,
        xingceQuestions,
        xingceRecords,
        errors,
        shenlunQuestions,
        shenlunAnswers,
        materials,
        hotspots,
        knowledgeItems,
        knowledgeCategories,
        professionalQuestions,
        professionalRecords,
        professionalNotes,
        mocks,
        interviewQuestions,
        interviewRecords,
        weeklyReview,
      ] = await Promise.all([
        api.dashboard(),
        api.getProfile(),
        api.todayPlan(),
        api.abilityProfile(),
        api.listPositions(),
        api.listAnnouncements(),
        api.listAnnouncementReminders(),
        api.listXingceQuestions(),
        api.listXingceRecords(),
        api.listErrors(),
        api.listShenlunQuestions(),
        api.listShenlunAnswers(),
        api.listMaterials(),
        api.listHotspots(),
        api.listKnowledgeItems(),
        api.listKnowledgeCategories(),
        api.listProfessionalQuestions(),
        api.listProfessionalRecords(),
        api.listProfessionalNotes(),
        api.listMocks(),
        api.listInterviewQuestions(),
        api.listInterviewRecords(),
        api.weeklyReview(),
      ]);
      let adminUsers = [];
      try {
        adminUsers = (await api.adminUsers()).records || [];
      } catch (error) {
        adminUsers = [];
      }
      setState({
        online: true,
        loading: false,
        error: "",
        dashboard,
        profile,
        plan,
        ability,
        positions: unwrapPage(positions),
        announcements: unwrapPage(announcements),
        announcementReminders: unwrapPage(announcementReminders),
        xingceQuestions: unwrapPage(xingceQuestions),
        xingceRecords: unwrapPage(xingceRecords),
        errors: unwrapPage(errors),
        shenlunQuestions: unwrapPage(shenlunQuestions),
        shenlunAnswers: unwrapPage(shenlunAnswers),
        materials: unwrapPage(materials),
        hotspots: unwrapPage(hotspots),
        knowledgeItems: unwrapPage(knowledgeItems),
        knowledgeCategories: knowledgeCategories.categories || [],
        professionalQuestions: unwrapPage(professionalQuestions),
        professionalRecords: unwrapPage(professionalRecords),
        professionalNotes: unwrapPage(professionalNotes),
        mocks: unwrapPage(mocks),
        interviewQuestions: unwrapPage(interviewQuestions),
        interviewRecords: unwrapPage(interviewRecords),
        adminUsers,
        weeklyReview,
        isAdmin: auth?.user?.role === "admin",
      });
    } catch (error) {
      if (!getStoredAuth()?.token) {
        setAuth(null);
      }
      setState((prev) => ({
        ...prev,
        online: false,
        loading: false,
        error: getStoredAuth()?.token
          ? "后端未连接，当前展示本地预览数据。启动 FastAPI 后可保存真实数据。"
          : "登录已过期，请重新登录。",
      }));
    }
  }

  useEffect(() => {
    if (auth?.token) {
      loadAll();
    } else {
      setState((prev) => ({ ...prev, loading: false }));
    }
  }, [auth?.token]);

  function showToast(message) {
    setToast(message);
    window.setTimeout(() => setToast(""), 2600);
  }

  async function runAction(action, successText) {
    try {
      const result = await action();
      await loadAll();
      showToast(successText);
      return result;
    } catch (error) {
      showToast(error.message || "操作失败");
      throw error;
    }
  }

  const activeLabel = navItems.find((item) => item.key === active)?.label || "首页";
  const totalStudyHours = Math.floor((state.profile.daily_study_minutes || 0) / 60);
  const totalStudyMinutes = (state.profile.daily_study_minutes || 0) % 60;
  const currentUserName = auth?.user?.username || auth?.user?.email || "备考用户";
  const currentUserEmail = auth?.user?.email || "本地账号";

  async function handleAuthed(data) {
    setStoredAuth(data);
    setAuth(data);
    showToast("登录成功，已进入个人工作台");
  }

  async function handleLogout() {
    try {
      await api.logout();
    } catch (error) {
      // 退出时即使后端暂时不可用，也清理本地登录态。
    }
    clearStoredAuth();
    setAuth(null);
    setState(initialState);
    showToast("已退出登录");
  }

  if (!auth?.token) {
    return <AuthPage onAuthed={handleAuthed} />;
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">考</div>
          <div>
            <strong>公考复习系统</strong>
            <span>上岸驾驶舱</span>
          </div>
        </div>

        <nav className="nav">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.key}
                className={`nav-item ${active === item.key ? "active" : ""}`}
                onClick={() => setActive(item.key)}
              >
                <Icon size={18} />
                <span>{item.label}</span>
                <small>{item.desc}</small>
              </button>
            );
          })}
        </nav>

        <div className="sidebar-card">
          <span className="muted">2026省考倒计时</span>
          <strong>{state.profile.current_stage || "强化刷题"}</strong>
          <p>每天 {state.profile.daily_study_minutes || 180} 分钟，优先补强资料分析和申论要点。</p>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div className="topbar-title">
            <h1>{active === "dashboard" ? "上岸驾驶舱" : activeLabel}</h1>
            <p>{state.profile.target_exam || "2026省考"} / {state.profile.target_region || "山东省考生"} · {state.online ? "后端已连接" : "本地预览模式"}</p>
          </div>
          <div className="topbar-metrics">
            <span><Timer size={17} /> 学习时长 <strong>{totalStudyHours}h {totalStudyMinutes}m</strong></span>
            <span><ChartNoAxesCombined size={17} /> 正确率 <strong>{state.dashboard.xingceAccuracy || 0}%</strong></span>
            <span><Trophy size={17} /> 模考排名 <strong>前 23%</strong></span>
            <span><CalendarDays size={17} /> 今日学习 <strong>{state.dashboard.today}</strong></span>
          </div>
          <div className="top-actions">
            <label className="search-box">
              <Search size={16} />
              <input placeholder="搜索题目、知识点、任务..." />
            </label>
            <div className="user-chip" title={currentUserEmail}>
              <UserRound size={16} />
              <span>{currentUserName}</span>
            </div>
            <button className="icon-button" onClick={loadAll} aria-label="刷新数据"><RefreshCw size={17} /></button>
            <button className="primary-button" onClick={() => setActive("coach")}><Bot size={17} /> AI教练</button>
            <button className="ghost-button" onClick={handleLogout}><LogOut size={17} /> 退出</button>
          </div>
        </header>

        {state.error && <div className="notice">{state.error}</div>}
        {toast && <div className="toast">{toast}</div>}

        {active === "dashboard" && <DashboardCockpit state={state} setState={setState} setActive={setActive} runAction={runAction} />}
        {active === "profile" && <ProfilePage profile={state.profile} runAction={runAction} />}
        {active === "positions" && <PositionsPage positions={state.positions} runAction={runAction} />}
        {active === "announcements" && <AnnouncementsPage announcements={state.announcements} reminders={state.announcementReminders} runAction={runAction} refresh={loadAll} />}
        {active === "xingce" && <XingcePage state={state} runAction={runAction} />}
        {active === "shenlun" && <ShenlunPage state={state} runAction={runAction} />}
        {active === "materials" && <MaterialsPage materials={state.materials} runAction={runAction} />}
        {active === "hotspots" && <HotspotsPage hotspots={state.hotspots} runAction={runAction} refresh={loadAll} isAdmin={state.isAdmin} />}
        {active === "knowledge" && <KnowledgePage knowledgeItems={state.knowledgeItems} knowledgeCategories={state.knowledgeCategories} runAction={runAction} refresh={loadAll} isAdmin={state.isAdmin} />}
        {active === "visualization" && <VisualizationPage />}
        {active === "professional" && <ProfessionalPage state={state} runAction={runAction} />}
        {active === "mocks" && <MocksPage mocks={state.mocks} runAction={runAction} />}
        {active === "interview" && <InterviewPage state={state} runAction={runAction} />}
        {active === "reviews" && <ReviewsPage weeklyReview={state.weeklyReview} runAction={runAction} refresh={loadAll} />}
        {active === "coach" && <CoachPage plan={state.plan} ability={state.ability} adminUsers={state.adminUsers} runAction={runAction} />}
        {active === "import" && <ImportPage runAction={runAction} />}
      </main>
    </div>
  );
}

function AuthPage({ onAuthed }) {
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({
    username: "本地管理员",
    email: "admin@example.com",
    account: "admin@example.com",
    password: "",
  });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function update(key, value) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  async function submit(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const data = mode === "login"
        ? await api.login({ account: form.account || form.email, password: form.password })
        : await api.register({ username: form.username, email: form.email, password: form.password });
      onAuthed(data);
    } catch (err) {
      setError(err.message || "认证失败，请检查账号和后端服务。");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-card">
        <div className="brand auth-brand">
          <div className="brand-mark">考</div>
          <div>
            <strong>公考复习系统</strong>
            <span>登录后进入个人隔离工作台</span>
          </div>
        </div>
        <div>
          <h1>{mode === "login" ? "登录账号" : "注册新账号"}</h1>
          <p>默认本地账号可直接登录：admin@example.com / admin123456。部署使用时请在 `.env` 中修改默认密码。</p>
        </div>
        <form className="auth-form" onSubmit={submit}>
          {mode === "register" && (
            <Field label="用户名" value={form.username} onChange={(value) => update("username", value)} />
          )}
          {mode === "login" ? (
            <Field label="邮箱或用户名" value={form.account} onChange={(value) => update("account", value)} />
          ) : (
            <Field label="邮箱" value={form.email} onChange={(value) => update("email", value)} />
          )}
          <Field label="密码" type="password" value={form.password} onChange={(value) => update("password", value)} />
          {error && <div className="notice">{error}</div>}
          <button className="primary-button" disabled={loading}>
            {loading ? "处理中..." : mode === "login" ? "登录" : "注册并进入"}
          </button>
        </form>
        <button className="link-button" onClick={() => setMode(mode === "login" ? "register" : "login")}>
          {mode === "login" ? "没有账号？注册一个" : "已有账号？去登录"}
        </button>
      </section>
    </main>
  );
}

function Dashboard({ state, setState, setActive, runAction }) {
  const planTasks = state.plan?.tasks || [];
  const completed = planTasks.filter((task) => task.done).length;
  const planPercent = planTasks.length ? Math.round((completed / planTasks.length) * 100) : 0;
  const reminders = state.announcementReminders || [];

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

  return (
    <section className="dashboard-grid">
      <div className="hero-panel">
        <div>
          <span className="hero-kicker">今日重点</span>
          <h2>稳住薄弱点，推进完整备考闭环</h2>
          <p>{state.plan.ai_suggestion}</p>
        </div>
        <div className="hero-actions">
          <button className="primary-button" onClick={() => setActive("xingce")}>开始行测训练</button>
          <button className="ghost-button" onClick={() => setActive("shenlun")}>提交申论答案</button>
        </div>
      </div>

      <MetricGrid dashboard={state.dashboard} />

      <Panel title="近期公告提醒" action={`${state.dashboard.upcomingReminders || reminders.length} 个节点`}>
        {reminders.length ? (
          <div className="compact-list">
            {reminders.slice(0, 4).map((item) => (
              <div className={`list-row reminder-${item.level}`} key={`${item.announcementId}-${item.eventName}`}>
                <div>
                  <strong>{item.examName} · {item.eventName}</strong>
                  <span>{item.eventDate}</span>
                </div>
                <em>{item.daysLeft === 0 ? "今天" : `${item.daysLeft} 天后`}</em>
              </div>
            ))}
          </div>
        ) : (
          <Empty text="未来 30 天暂无开启提醒的考试节点" />
        )}
        <button className="link-button" onClick={() => setActive("announcements")}>管理公告节点</button>
      </Panel>

      <Panel title="今日计划" action={`${planPercent}% 完成`}>
        <div className="task-list">
          {planTasks.map((task, index) => (
            <label className="task-row" key={`${task.title}-${index}`}>
              <input type="checkbox" checked={!!task.done} onChange={(event) => toggleTask(index, event.target.checked)} />
              <span>{task.title}</span>
              <small>{task.module}</small>
            </label>
          ))}
        </div>
        <button className="link-button" onClick={() => runAction(api.generatePlan, "已重新生成今日计划")}>
          重新生成 AI 计划
        </button>
      </Panel>

      <Panel title="行测稳定性" action={`${state.dashboard.xingceAccuracy}% 正确率`}>
        <div className="module-bars">
          <Progress label="图推专项" value={68} />
          <Progress label="逻辑判断" value={74} />
          <Progress label="资料分析" value={82} />
          <Progress label="言语理解" value={76} />
        </div>
      </Panel>

      <Panel title="岗位提醒" action={`${state.positions.length} 个目标`}>
        <div className="compact-list">
          {(state.positions.length ? state.positions : []).slice(0, 3).map((item) => (
            <div className="list-row" key={item.id}>
              <div>
                <strong>{item.position_name}</strong>
                <span>{item.recruit_unit}</span>
              </div>
              <em>{item.match_result || "待分析"}</em>
            </div>
          ))}
        </div>
      </Panel>

      <Panel title="AI 教练快照" action="可执行建议">
        <p className="coach-brief">
          {state.ability?.prioritySuggestions || "建议优先完成错题复盘，再做薄弱模块限时训练。"}
        </p>
        <button className="link-button" onClick={() => setActive("coach")}>打开完整教练</button>
      </Panel>
    </section>
  );
}

function MetricGrid({ dashboard }) {
  const metrics = [
    ["目标岗位", dashboard.positions, "已纳入跟踪"],
    ["公告节点", dashboard.announcements, "报名/笔试提醒"],
    ["素材沉淀", dashboard.materials, "可用于申论/面试"],
    ["行测记录", dashboard.xingceRecords, "累计训练"],
    ["申论批改", dashboard.shenlunAnswers, "已提交答案"],
    ["专业专项", dashboard.professionalRecords, "岗位科目训练"],
    ["模考复盘", dashboard.mockExams, "完整模拟"],
    ["学习复盘", dashboard.studyReviews, "每日/每周总结"],
    ["近期提醒", dashboard.upcomingReminders || 0, "30 天内节点"],
  ];
  return (
    <div className="metric-grid">
      {metrics.map(([label, value, desc]) => (
        <div className="metric-card" key={label}>
          <span>{label}</span>
          <strong>{value}</strong>
          <small>{desc}</small>
        </div>
      ))}
    </div>
  );
}

function ProfilePage({ profile, runAction }) {
  const [form, setForm] = useState(profile);
  useEffect(() => setForm(profile), [profile]);

  function update(key, value) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  return (
    <div className="two-column">
      <Panel title="备考档案" action="个人目标">
        <FormGrid>
          <Field label="目标考试" value={form.target_exam} onChange={(value) => update("target_exam", value)} />
          <Field label="目标地区" value={form.target_region} onChange={(value) => update("target_region", value)} />
          <Field label="岗位方向" value={form.target_position_direction} onChange={(value) => update("target_position_direction", value)} />
          <Field label="当前阶段" value={form.current_stage} onChange={(value) => update("current_stage", value)} />
          <Field label="每日分钟" type="number" value={form.daily_study_minutes} onChange={(value) => update("daily_study_minutes", Number(value))} />
          <Field label="行测水平" value={form.current_xingce_level} onChange={(value) => update("current_xingce_level", value)} />
          <Field label="申论水平" value={form.current_shenlun_level} onChange={(value) => update("current_shenlun_level", value)} />
        </FormGrid>
        <div className="toggle-row">
          <label><input type="checkbox" checked={!!form.need_professional_subject} onChange={(e) => update("need_professional_subject", e.target.checked ? 1 : 0)} /> 需要专业科目</label>
          <label><input type="checkbox" checked={!!form.entered_interview} onChange={(e) => update("entered_interview", e.target.checked ? 1 : 0)} /> 已经进面</label>
        </div>
        <button className="primary-button" onClick={() => runAction(() => api.saveProfile(form), "备考档案已保存")}>保存档案</button>
      </Panel>

      <Panel title="系统默认画像" action="动态更新">
        <div className="profile-summary">
          <SummaryItem label="目标" value={`${form.target_exam} · ${form.target_region}`} />
          <SummaryItem label="阶段" value={form.current_stage} />
          <SummaryItem label="专业科目" value={boolText(form.need_professional_subject)} />
          <SummaryItem label="面试状态" value={boolText(form.entered_interview)} />
        </div>
        <p className="coach-brief">
          当前策略：行测优先稳住图推和资料分析，申论优先建立素材库、训练归纳概括和机关表达。
        </p>
      </Panel>
    </div>
  );
}

function PositionsPage({ positions, runAction }) {
  const emptyForm = {
    exam_name: "2026 省考",
    recruit_unit: "",
    position_name: "",
    recruit_count: 1,
    education_requirement: "本科及以上",
    major_requirement: "不限",
    political_requirement: "不限",
    grassroots_requirement: "不限",
    previous_interview_score: 70,
    previous_competition_ratio: "80:1",
  };
  const [form, setForm] = useState({
    ...emptyForm,
  });
  const [editingId, setEditingId] = useState(null);

  function update(key, value) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  function startEdit(item) {
    setEditingId(item.id);
    setForm({
      exam_name: item.exam_name || "",
      recruit_unit: item.recruit_unit || "",
      position_name: item.position_name || "",
      recruit_count: item.recruit_count || 1,
      education_requirement: item.education_requirement || "",
      major_requirement: item.major_requirement || "",
      political_requirement: item.political_requirement || "不限",
      grassroots_requirement: item.grassroots_requirement || "不限",
      previous_interview_score: item.previous_interview_score || 0,
      previous_competition_ratio: item.previous_competition_ratio || "",
    });
  }

  function resetForm() {
    setEditingId(null);
    setForm({ ...emptyForm });
  }

  async function savePosition() {
    if (editingId) {
      await runAction(() => api.updatePosition(editingId, form), "岗位已更新");
    } else {
      await runAction(() => api.createPosition(form), "岗位已新增");
    }
    resetForm();
  }

  return (
    <div className="content-stack">
      <Panel title={editingId ? "编辑目标岗位" : "新增目标岗位"} action="冲稳保分析">
        <FormGrid>
          <Field label="考试名称" value={form.exam_name} onChange={(value) => update("exam_name", value)} />
          <Field label="招录单位" value={form.recruit_unit} onChange={(value) => update("recruit_unit", value)} />
          <Field label="岗位名称" value={form.position_name} onChange={(value) => update("position_name", value)} />
          <Field label="招录人数" type="number" value={form.recruit_count} onChange={(value) => update("recruit_count", Number(value))} />
          <Field label="学历要求" value={form.education_requirement} onChange={(value) => update("education_requirement", value)} />
          <Field label="专业要求" value={form.major_requirement} onChange={(value) => update("major_requirement", value)} />
          <Field label="历年进面分" type="number" value={form.previous_interview_score} onChange={(value) => update("previous_interview_score", Number(value))} />
          <Field label="竞争比" value={form.previous_competition_ratio} onChange={(value) => update("previous_competition_ratio", value)} />
        </FormGrid>
        <div className="button-row">
          <button className="primary-button" onClick={savePosition}>{editingId ? "保存修改" : "保存岗位"}</button>
          {editingId && <button className="ghost-button" onClick={resetForm}>取消编辑</button>}
        </div>
      </Panel>

      <Panel title="岗位清单" action={`${positions.length} 个`}>
        <DataTable
          columns={["考试", "单位", "岗位", "人数", "进面分", "竞争比", "匹配"]}
          rows={positions.map((item) => [
            item.exam_name,
            item.recruit_unit,
            item.position_name,
            item.recruit_count,
            item.previous_interview_score,
            item.previous_competition_ratio,
            item.match_result || "待分析",
            <div className="inline-actions">
              <button className="mini-button" onClick={() => runAction(() => api.analyzePosition(item.id), "岗位分析已更新")}>分析</button>
              <button className="mini-button" onClick={() => startEdit(item)}>编辑</button>
              <button className="mini-button danger" onClick={() => {
                if (window.confirm("确认删除这个岗位吗？")) {
                  runAction(() => api.deletePosition(item.id), "岗位已删除");
                }
              }}>删除</button>
            </div>,
          ])}
        />
      </Panel>
    </div>
  );
}

function AnnouncementsPage({ announcements, reminders, runAction, refresh }) {
  const emptyForm = {
    exam_name: "2026 省考",
    announcement_url: "",
    announcement_date: new Date().toISOString().slice(0, 10),
    registration_start: "",
    registration_end: "",
    payment_deadline: "",
    admission_ticket_date: "",
    written_exam_date: "",
    score_release_date: "",
    interview_date: "",
    reminder_enabled: true,
  };
  const [form, setForm] = useState({ ...emptyForm });
  const [editingId, setEditingId] = useState(null);

  function update(key, value) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  function startEdit(item) {
    setEditingId(item.id);
    setForm({
      exam_name: item.exam_name || "",
      announcement_url: item.announcement_url || "",
      announcement_date: item.announcement_date || "",
      registration_start: item.registration_start || "",
      registration_end: item.registration_end || "",
      payment_deadline: item.payment_deadline || "",
      admission_ticket_date: item.admission_ticket_date || "",
      written_exam_date: item.written_exam_date || "",
      score_release_date: item.score_release_date || "",
      interview_date: item.interview_date || "",
      reminder_enabled: item.reminder_enabled ?? true,
    });
  }

  function resetForm() {
    setEditingId(null);
    setForm({ ...emptyForm });
  }

  async function saveAnnouncement() {
    if (editingId) {
      await runAction(() => api.updateAnnouncement(editingId, form), "公告已更新");
    } else {
      await runAction(() => api.createAnnouncement(form), "公告已新增");
    }
    resetForm();
    refresh();
  }

  async function deleteAnnouncement(id) {
    if (window.confirm("确认删除这个公告吗？")) {
      await runAction(() => api.deleteAnnouncement(id), "公告已删除");
      refresh();
    }
  }

  return (
    <div className="content-stack">
      <Panel title={editingId ? "编辑公告节点" : "新增公告节点"} action="报名/缴费/笔试/面试">
        <FormGrid>
          <Field label="考试名称" value={form.exam_name} onChange={(value) => update("exam_name", value)} />
          <Field label="公告链接" value={form.announcement_url} onChange={(value) => update("announcement_url", value)} />
          <Field label="公告日期" type="date" value={form.announcement_date} onChange={(value) => update("announcement_date", value)} />
          <Field label="报名开始" type="date" value={form.registration_start} onChange={(value) => update("registration_start", value)} />
          <Field label="报名截止" type="date" value={form.registration_end} onChange={(value) => update("registration_end", value)} />
          <Field label="缴费截止" type="date" value={form.payment_deadline} onChange={(value) => update("payment_deadline", value)} />
          <Field label="准考证打印" type="date" value={form.admission_ticket_date} onChange={(value) => update("admission_ticket_date", value)} />
          <Field label="笔试日期" type="date" value={form.written_exam_date} onChange={(value) => update("written_exam_date", value)} />
          <Field label="成绩公布" type="date" value={form.score_release_date} onChange={(value) => update("score_release_date", value)} />
          <Field label="面试日期" type="date" value={form.interview_date} onChange={(value) => update("interview_date", value)} />
        </FormGrid>
        <div className="toggle-row">
          <label>
            <input type="checkbox" checked={form.reminder_enabled} onChange={(e) => update("reminder_enabled", e.target.checked)} />
            开启提醒
          </label>
        </div>
        <div className="button-row">
          <button className="primary-button" onClick={saveAnnouncement}>{editingId ? "保存修改" : "保存公告节点"}</button>
          {editingId && <button className="ghost-button" onClick={resetForm}>取消编辑</button>}
        </div>
      </Panel>

      <Panel title="关键节点清单" action={`${announcements.length} 条`}>
        <DataTable
          columns={["考试", "公告", "报名截止", "缴费截止", "准考证", "笔试", "面试", "提醒", "操作"]}
          rows={announcements.map((item) => [
            item.exam_name,
            item.announcement_date || "-",
            item.registration_end || "-",
            item.payment_deadline || "-",
            item.admission_ticket_date || "-",
            item.written_exam_date || "-",
            item.interview_date || "-",
            item.reminder_enabled ? "开启" : "关闭",
            <div className="inline-actions">
              <button className="mini-button" onClick={() => startEdit(item)}>编辑</button>
              <button className="mini-button danger" onClick={() => deleteAnnouncement(item.id)}>删除</button>
            </div>,
          ])}
        />
      </Panel>

      <Panel title="未来 30 天提醒" action={`${reminders.length} 个`}>
        {reminders.length ? (
          <div className="compact-list">
            {reminders.map((item) => (
              <div className={`list-row reminder-${item.level}`} key={`${item.announcementId}-${item.eventName}-${item.eventDate}`}>
                <div>
                  <strong>{item.examName} · {item.eventName}</strong>
                  <span>{item.eventDate}</span>
                </div>
                <em>{item.daysLeft === 0 ? "今天" : `${item.daysLeft} 天后`}</em>
              </div>
            ))}
          </div>
        ) : (
          <Empty text="暂无近期提醒。新增公告节点并开启提醒后会显示在这里。" />
        )}
      </Panel>
    </div>
  );
}

function XingcePage({ state, runAction }) {
  const question = state.xingceQuestions[0];
  const [answer, setAnswer] = useState("A");
  const [errorReason, setErrorReason] = useState("规律类型判断错");
  const [aiExplain, setAiExplain] = useState("");

  return (
    <div className="two-column">
      <Panel title="专项训练" action="图推优先">
        {question ? (
          <div className="question-card">
            <span className="tag">{question.module} · {question.sub_module}</span>
            <h3>{question.stem}</h3>
            <div className="option-grid">
              {(question.options || []).map((option) => (
                <button className={answer === option ? "option active" : "option"} key={option} onClick={() => setAnswer(option)}>
                  {option}
                </button>
              ))}
            </div>
            <div className="button-row">
              <button className="primary-button" onClick={() => runAction(() => api.submitXingceRecord({
                questionId: question.id,
                userAnswer: answer,
                timeSpentSeconds: 55,
                practiceMode: "专项",
              }), "作答已记录")}>提交作答</button>
              <button className="ghost-button" onClick={async () => {
                const result = await runAction(() => api.explainXingce(question.id), "AI 讲题已生成");
                setAiExplain(result.explanation);
              }}>AI 讲题</button>
            </div>
            {aiExplain && <div className="ai-box">{aiExplain}</div>}
          </div>
        ) : <Empty text="暂无行测题目" />}
      </Panel>

      <Panel title="错题复盘" action={`${state.errors.length} 条`}>
        <FormGrid>
          <label className="field">
            <span>错因类型</span>
            <select value={errorReason} onChange={(e) => setErrorReason(e.target.value)}>
              <option>规律类型判断错</option>
              <option>方向看错</option>
              <option>特殊元素没抓住</option>
              <option>数错点线面</option>
              <option>时间压力下乱选</option>
            </select>
          </label>
        </FormGrid>
        <button className="primary-button" disabled={!question} onClick={() => runAction(() => api.createError({
          questionId: question.id,
          errorReason,
          errorDetail: "训练后手动记录，后续复盘时重点回看第一眼判断方向。",
        }), "错题复盘已记录")}>加入错题复盘</button>
        <div className="compact-list">
          {state.errors.slice(0, 6).map((item) => (
            <div className="list-row" key={item.id}>
              <div>
                <strong>{item.error_reason}</strong>
                <span>{item.error_detail || "暂无说明"}</span>
              </div>
              <em>{item.review_status}</em>
            </div>
          ))}
        </div>
      </Panel>

      <Panel title="训练记录" action={`${state.xingceRecords.length} 条`}>
        <DataTable
          columns={["模块", "子模块", "答案", "结果", "耗时"]}
          rows={state.xingceRecords.map((item) => [
            item.module,
            item.sub_module,
            item.user_answer,
            item.is_correct ? "正确" : "错误",
            `${item.time_spent_seconds}s`,
          ])}
        />
      </Panel>
    </div>
  );
}

function ShenlunPage({ state, runAction }) {
  const question = state.shenlunQuestions[0];
  const [answer, setAnswer] = useState("");
  const [review, setReview] = useState(null);

  async function submitAndReview() {
    const saved = await runAction(() => api.submitShenlunAnswer({
      questionId: question?.id || 1,
      answerContent: answer,
    }), "申论答案已提交");
    const result = await runAction(() => api.reviewShenlun(saved.id), "AI 批改已完成");
    setReview(result);
  }

  return (
    <div className="two-column wide-left">
      <Panel title="申论小题训练" action={question?.question_type || "归纳概括题"}>
        {question && (
          <div className="material-box">
            <strong>材料</strong>
            <p>{question.material}</p>
            <strong>要求</strong>
            <p>{question.requirement}</p>
          </div>
        )}
        <label className="field">
          <span>我的答案</span>
          <textarea rows={9} value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder="在这里输入申论答案，建议按要点分条作答。" />
        </label>
        <button className="primary-button" disabled={!answer.trim()} onClick={submitAndReview}>提交并 AI 批改</button>
      </Panel>

      <Panel title="批改结果" action="DeepSeek / 本地降级">
        {review ? (
          <div className="review-box">
            <SummaryItem label="预计得分" value={review.scoreRange} />
            <SummaryItem label="核心问题" value={review.mainProblem} />
            <p>{review.logicAdvice}</p>
            <div className="ai-box">{review.optimizedAnswer}</div>
          </div>
        ) : (
          <Empty text="提交答案后会显示批改结果" />
        )}
      </Panel>

      <Panel title="历史答案" action={`${state.shenlunAnswers.length} 条`}>
        <div className="compact-list">
          {state.shenlunAnswers.slice(0, 6).map((item) => (
            <div className="list-row" key={item.id}>
              <div>
                <strong>{item.score_range || "待批改"}</strong>
                <span>{item.answer_content}</span>
              </div>
              <em>{item.word_count} 字</em>
            </div>
          ))}
        </div>
      </Panel>
    </div>
  );
}

function MaterialsPage({ materials, runAction }) {
  const emptyForm = {
    title: "",
    theme: "基层治理",
    background: "",
    case_detail: "",
    useful_expressions: "",
    essay_angles: "",
    favorite: true,
  };
  const [form, setForm] = useState({
    ...emptyForm,
  });
  const [editingId, setEditingId] = useState(null);

  function update(key, value) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  function startEdit(item) {
    setEditingId(item.id);
    setForm({
      title: item.title || "",
      theme: item.theme || "基层治理",
      background: item.background || "",
      case_detail: item.case_detail || "",
      useful_expressions: item.useful_expressions || "",
      essay_angles: item.essay_angles || "",
      favorite: !!item.favorite,
    });
  }

  function resetForm() {
    setEditingId(null);
    setForm({ ...emptyForm });
  }

  async function saveMaterial() {
    const payload = {
      ...form,
      applicableQuestionTypes: ["大作文", "综合分析题", "面试"],
    };
    if (editingId) {
      await runAction(() => api.updateMaterial(editingId, payload), "素材已更新");
    } else {
      await runAction(() => api.createMaterial(payload), "素材已保存");
    }
    resetForm();
  }

  return (
    <div className="content-stack">
      <Panel title={editingId ? "编辑素材" : "新增素材"} action="申论/面试共用">
        <FormGrid>
          <Field label="标题" value={form.title} onChange={(value) => update("title", value)} />
          <Field label="主题" value={form.theme} onChange={(value) => update("theme", value)} />
          <Field label="背景" value={form.background} onChange={(value) => update("background", value)} />
          <Field label="典型案例" value={form.case_detail} onChange={(value) => update("case_detail", value)} />
          <Field label="可用表达" value={form.useful_expressions} onChange={(value) => update("useful_expressions", value)} />
          <Field label="作文角度" value={form.essay_angles} onChange={(value) => update("essay_angles", value)} />
        </FormGrid>
        <div className="button-row">
          <button className="primary-button" onClick={saveMaterial}>{editingId ? "保存修改" : "保存素材"}</button>
          {editingId && <button className="ghost-button" onClick={resetForm}>取消编辑</button>}
        </div>
      </Panel>

      <div className="card-grid">
        {materials.map((item) => (
          <article className="material-card" key={item.id}>
            <div>
              <span className="tag">{item.theme}</span>
              <h3>{item.title}</h3>
              <p>{item.background}</p>
              <strong>可用表达</strong>
              <p>{item.useful_expressions}</p>
            </div>
            <div className="inline-actions">
              <button className="mini-button" onClick={() => runAction(() => api.toggleMaterial(item.id), "收藏状态已更新")}>
                {item.favorite ? "已收藏" : "收藏"}
              </button>
              <button className="mini-button" onClick={() => startEdit(item)}>编辑</button>
              <button className="mini-button danger" onClick={() => {
                if (window.confirm("确认删除这条素材吗？")) {
                  runAction(() => api.deleteMaterial(item.id), "素材已删除");
                }
              }}>删除</button>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}

function HotspotsPage({ hotspots, runAction, refresh, isAdmin }) {
  const [title, setTitle] = useState("数字中国建设");
  const [sourceText, setSourceText] = useState("");
  const [result, setResult] = useState(null);
  const [showAddForm, setShowAddForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState({
    title: "",
    category: "政策热点",
    plainExplanation: "",
    policyBackground: "",
    shenlunAngles: "",
    interviewAngles: "",
    goldenSentences: "",
    source: "",
  });

  function updateForm(key, value) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  function startEdit(item) {
    setEditingId(item.id);
    setShowAddForm(true);
    setForm({
      title: item.title || "",
      category: item.category || "政策热点",
      plainExplanation: item.plain_explanation || "",
      policyBackground: item.policy_background || "",
      shenlunAngles: item.shenlun_angles || "",
      interviewAngles: item.interview_angles || "",
      goldenSentences: item.golden_sentences || "",
      source: item.source || "",
    });
  }

  function resetForm() {
    setEditingId(null);
    setShowAddForm(false);
    setForm({
      title: "",
      category: "政策热点",
      plainExplanation: "",
      policyBackground: "",
      shenlunAngles: "",
      interviewAngles: "",
      goldenSentences: "",
      source: "",
    });
  }

  async function saveHotspot() {
    const payload = {
      title: form.title,
      category: form.category,
      plain_explanation: form.plainExplanation,
      policy_background: form.policyBackground,
      shenlun_angles: form.shenlunAngles,
      interview_angles: form.interviewAngles,
      golden_sentences: form.goldenSentences,
      source: form.source,
    };
    if (editingId) {
      await runAction(() => api.updateHotspot(editingId, payload), "热点已更新");
    } else {
      await runAction(() => api.createHotspot(payload), "热点已新增");
    }
    resetForm();
    refresh();
  }

  async function deleteHotspot(id) {
    if (window.confirm("确认删除这条热点吗？")) {
      await runAction(() => api.deleteHotspot(id), "热点已删除");
      refresh();
    }
  }

  return (
    <div className="two-column">
      <Panel title="热点解读" action="AI 转素材">
        <Field label="热点标题" value={title} onChange={setTitle} />
        <label className="field">
          <span>政策或新闻摘要</span>
          <textarea rows={6} value={sourceText} onChange={(e) => setSourceText(e.target.value)} placeholder="粘贴政策、新闻或自己的摘录。" />
        </label>
        <button className="primary-button" onClick={async () => {
          const data = await runAction(() => api.interpretHotspot({ title, sourceText }), "热点解读已生成");
          setResult(data);
        }}>生成解读</button>
        {result && <div className="ai-box">{result.plainExplanation}</div>}
      </Panel>

      <Panel title="热点库" action={`${hotspots.length} 条`}>
        {isAdmin && (
          <div className="button-row">
            <button className="primary-button" onClick={() => setShowAddForm(!showAddForm)}>
              {showAddForm ? "关闭表单" : "新增热点"}
            </button>
          </div>
        )}
        {isAdmin && showAddForm && (
          <div className="add-form-section">
            <h4>{editingId ? "编辑热点" : "新增热点"}</h4>
            <FormGrid>
              <Field label="标题" value={form.title} onChange={(v) => updateForm("title", v)} />
              <Field label="分类" value={form.category} onChange={(v) => updateForm("category", v)} />
            </FormGrid>
            <label className="field">
              <span>解读</span>
              <textarea rows={4} value={form.plainExplanation} onChange={(e) => updateForm("plainExplanation", e.target.value)} />
            </label>
            <label className="field">
              <span>政策背景</span>
              <textarea rows={3} value={form.policyBackground} onChange={(e) => updateForm("policyBackground", e.target.value)} />
            </label>
            <label className="field">
              <span>申论角度</span>
              <textarea rows={2} value={form.shenlunAngles} onChange={(e) => updateForm("shenlunAngles", e.target.value)} />
            </label>
            <label className="field">
              <span>面试角度</span>
              <textarea rows={2} value={form.interviewAngles} onChange={(e) => updateForm("interviewAngles", e.target.value)} />
            </label>
            <label className="field">
              <span>金句</span>
              <textarea rows={2} value={form.goldenSentences} onChange={(e) => updateForm("goldenSentences", e.target.value)} />
            </label>
            <label className="field">
              <span>来源</span>
              <input value={form.source} onChange={(e) => updateForm("source", e.target.value)} />
            </label>
            <div className="button-row">
              <button className="primary-button" onClick={saveHotspot}>{editingId ? "保存修改" : "保存热点"}</button>
              {editingId && <button className="ghost-button" onClick={resetForm}>取消编辑</button>}
            </div>
          </div>
        )}
        <div className="compact-list">
          {hotspots.map((item) => (
            <div className="list-row" key={item.id}>
              <div>
                <strong>{item.title}</strong>
                <span>{item.plain_explanation}</span>
              </div>
              <div className="inline-actions">
                <em>{item.category}</em>
                {isAdmin && (
                  <>
                    <button className="mini-button" onClick={() => startEdit(item)}>编辑</button>
                    <button className="mini-button danger" onClick={() => deleteHotspot(item.id)}>删除</button>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>
      </Panel>
    </div>
  );
}

function ProfessionalPage({ state, runAction }) {
  const question = state.professionalQuestions[0];
  const [answer, setAnswer] = useState("");
  const [aiExplain, setAiExplain] = useState("");
  const [noteForm, setNoteForm] = useState({
    subject: "行政执法",
    title: "",
    content: "",
    favorite: true,
  });
  const [questionForm, setQuestionForm] = useState({
    subject: "行政执法",
    knowledge_point: "",
    stem: "",
    optionsText: "A\nB\nC\nD",
    answer: "",
    explanation: "",
    difficulty: "中等",
  });

  return (
    <div className="two-column wide-left">
      <Panel title="专业科目专项训练" action={question?.subject || "岗位专项"}>
        {question ? (
          <div className="question-card">
            <span className="tag">{question.subject} · {question.knowledge_point}</span>
            <h3>{question.stem}</h3>
            <div className="option-grid">
              {(question.options || []).map((option) => (
                <button className={answer === option ? "option active" : "option"} key={option} onClick={() => setAnswer(option)}>
                  {option}
                </button>
              ))}
            </div>
            <div className="button-row">
              <button className="primary-button" disabled={!answer} onClick={() => runAction(() => api.submitProfessionalRecord({
                questionId: question.id,
                userAnswer: answer,
                timeSpentSeconds: 60,
              }), "专业科目作答已记录")}>提交作答</button>
              <button className="ghost-button" onClick={async () => {
                const result = await runAction(() => api.explainProfessional(question.id), "专业科目讲解已生成");
                setAiExplain(result.explanation);
              }}>AI 讲解</button>
            </div>
            {aiExplain && <div className="ai-box">{aiExplain}</div>}
          </div>
        ) : <Empty text="暂无专业科目题目" />}
      </Panel>

      <Panel title="考前速记卡" action={`${state.professionalNotes.length} 条`}>
        <FormGrid>
          <Field label="科目" value={noteForm.subject} onChange={(value) => setNoteForm((prev) => ({ ...prev, subject: value }))} />
          <Field label="标题" value={noteForm.title} onChange={(value) => setNoteForm((prev) => ({ ...prev, title: value }))} />
        </FormGrid>
        <label className="field">
          <span>速记内容</span>
          <textarea rows={5} value={noteForm.content} onChange={(e) => setNoteForm((prev) => ({ ...prev, content: e.target.value }))} placeholder="写成考前能直接看的短句、流程或易错点。" />
        </label>
        <button className="primary-button" disabled={!noteForm.title || !noteForm.content} onClick={() => runAction(() => api.createProfessionalNote(noteForm), "速记卡已保存")}>
          保存速记卡
        </button>
        <div className="compact-list">
          {state.professionalNotes.slice(0, 5).map((item) => (
            <div className="list-row" key={item.id}>
              <div>
                <strong>{item.title}</strong>
                <span>{item.content}</span>
              </div>
              <em>{item.subject}</em>
            </div>
          ))}
        </div>
      </Panel>

      <Panel title="新增专业题" action="自建题库">
        <FormGrid>
          <Field label="科目" value={questionForm.subject} onChange={(value) => setQuestionForm((prev) => ({ ...prev, subject: value }))} />
          <Field label="知识点" value={questionForm.knowledge_point} onChange={(value) => setQuestionForm((prev) => ({ ...prev, knowledge_point: value }))} />
          <Field label="答案" value={questionForm.answer} onChange={(value) => setQuestionForm((prev) => ({ ...prev, answer: value }))} />
          <Field label="难度" value={questionForm.difficulty} onChange={(value) => setQuestionForm((prev) => ({ ...prev, difficulty: value }))} />
        </FormGrid>
        <label className="field">
          <span>题干</span>
          <textarea rows={4} value={questionForm.stem} onChange={(e) => setQuestionForm((prev) => ({ ...prev, stem: e.target.value }))} />
        </label>
        <label className="field">
          <span>选项，每行一个</span>
          <textarea rows={4} value={questionForm.optionsText} onChange={(e) => setQuestionForm((prev) => ({ ...prev, optionsText: e.target.value }))} />
        </label>
        <label className="field">
          <span>解析</span>
          <textarea rows={4} value={questionForm.explanation} onChange={(e) => setQuestionForm((prev) => ({ ...prev, explanation: e.target.value }))} />
        </label>
        <button className="primary-button" disabled={!questionForm.stem || !questionForm.answer} onClick={() => runAction(() => api.createProfessionalQuestion({
          ...questionForm,
          options: questionForm.optionsText.split(/\r?\n/).map((item) => item.trim()).filter(Boolean),
        }), "专业题已加入题库")}>保存专业题</button>
      </Panel>

      <Panel title="专业训练记录" action={`${state.professionalRecords.length} 条`}>
        <DataTable
          columns={["科目", "知识点", "答案", "结果", "耗时"]}
          rows={state.professionalRecords.map((item) => [
            item.subject,
            item.knowledge_point,
            item.user_answer,
            item.is_correct ? "正确" : "错误",
            `${item.time_spent_seconds}s`,
          ])}
        />
      </Panel>
    </div>
  );
}

function MocksPage({ mocks, runAction }) {
  const [form, setForm] = useState({
    examName: "周末整套模考",
    examType: "行测+申论",
    xingceEstimatedScore: 68,
    shenlunScoreRange: "60-70分",
  });
  const [review, setReview] = useState("");
  const [report, setReport] = useState(null);

  return (
    <div className="content-stack">
      <Panel title="新增模考" action="周复盘依据">
        <FormGrid>
          <Field label="模考名称" value={form.examName} onChange={(value) => setForm((prev) => ({ ...prev, examName: value }))} />
          <Field label="模考类型" value={form.examType} onChange={(value) => setForm((prev) => ({ ...prev, examType: value }))} />
          <Field label="行测估分" type="number" value={form.xingceEstimatedScore} onChange={(value) => setForm((prev) => ({ ...prev, xingceEstimatedScore: Number(value) }))} />
          <Field label="申论区间" value={form.shenlunScoreRange} onChange={(value) => setForm((prev) => ({ ...prev, shenlunScoreRange: value }))} />
        </FormGrid>
        <button className="primary-button" onClick={() => runAction(() => api.createMock(form), "模考记录已保存")}>保存模考</button>
      </Panel>

      <Panel title="模考记录" action={`${mocks.length} 次`}>
        <DataTable
          columns={["名称", "类型", "行测", "申论", "总分", "操作"]}
          rows={mocks.map((item) => [
            item.exam_name,
            item.exam_type,
            item.xingce_estimated_score,
            item.shenlun_score_range,
            item.total_estimated_score,
            <div className="inline-actions">
              <button className="mini-button" onClick={async () => {
                const data = await runAction(() => api.mockReport(item.id), "模考报告已读取");
                setReport(data);
              }}>报告</button>
              <button className="mini-button" onClick={async () => {
                const data = await runAction(() => api.reviewMock(item.id), "AI 模考复盘已生成");
                setReview(data.review);
              }}>AI复盘</button>
            </div>,
          ])}
        />
        {report && (
          <div className="review-box">
            <SummaryItem label="模考名称" value={report.exam?.exam_name || "未命名"} />
            <SummaryItem label="下次建议" value={report.nextSuggestion || "继续保持周复盘"} />
            <p>{report.progressTrend || "暂无趋势数据"}</p>
          </div>
        )}
        {review && <div className="ai-box">{review}</div>}
      </Panel>
    </div>
  );
}

// ============================================================================
// Interview Camera Component with MediaPipe
// ============================================================================

function InterviewCamera({ onMetricsUpdate, isActive, onVideoBlob }) {
  const videoRef = React.useRef(null);
  const canvasRef = React.useRef(null);
  const [faceLandmarker, setFaceLandmarker] = React.useState(null);
  const [poseLandmarker, setPoseLandmarker] = React.useState(null);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState("");
  const [metrics, setMetrics] = React.useState({
    poseStability: 0,
    eyeContact: 0,
    expression: 0,
    gesture: 0,
    overall: 0
  });
  const [ws, setWs] = React.useState(null);
  const frameBufferRef = React.useRef([]);
  const mediaRecorderRef = React.useRef(null);
  const videoChunksRef = React.useRef([]);

  // Initialize MediaPipe
  React.useEffect(() => {
    if (!isActive) return;

    async function initMediaPipe() {
      try {
        const { FilesetResolver, FaceLandmarker, PoseLandmarker } = await import("@mediapipe/tasks-vision");

        const vision = await FilesetResolver.forVisionTasks(
          "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@latest/wasm"
        );

        const face = await FaceLandmarker.createFromOptions(vision, {
          baseOptions: {
            modelAssetPath: "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/face_landmarker.task",
            delegate: "GPU"
          },
          outputFaceBlendshapes: true,
          runningMode: "VIDEO",
          numFaces: 1
        });

        const pose = await PoseLandmarker.createFromOptions(vision, {
          baseOptions: {
            modelAssetPath: "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task",
            delegate: "GPU"
          },
          runningMode: "VIDEO",
          numPoses: 1
        });

        setFaceLandmarker(face);
        setPoseLandmarker(pose);
        setLoading(false);
      } catch (err) {
        setError("MediaPipe初始化失败: " + err.message);
        setLoading(false);
      }
    }

    initMediaPipe();
  }, [isActive]);

  // Initialize camera and MediaRecorder
  React.useEffect(() => {
    if (!isActive) return;

    navigator.mediaDevices.getUserMedia({ video: { width: 320, height: 240 } })
      .then(stream => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          videoRef.current.play();
        }

        // Start MediaRecorder for video capture
        try {
          const mimeType = MediaRecorder.isTypeSupported('video/webm;codecs=vp9')
            ? 'video/webm;codecs=vp9'
            : MediaRecorder.isTypeSupported('video/webm;codecs=vp8')
            ? 'video/webm;codecs=vp8'
            : 'video/webm';

          const recorder = new MediaRecorder(stream, { mimeType });
          videoChunksRef.current = [];

          recorder.ondataavailable = (event) => {
            if (event.data && event.data.size > 0) {
              videoChunksRef.current.push(event.data);
            }
          };

          recorder.start(1000); // Collect data every 1 second
          mediaRecorderRef.current = recorder;
        } catch (err) {
          console.warn("MediaRecorder initialization failed:", err);
        }
      })
      .catch(err => {
        setError("摄像头启动失败: " + err.message);
      });
  }, [isActive]);

  // WebSocket connection
  React.useEffect(() => {
    if (!isActive) return;

    const sessionId = Date.now();
    const websocket = new WebSocket(`ws://127.0.0.1:8000/ws/interview/${sessionId}`);

    websocket.onopen = () => {
      console.log("WebSocket connected for interview metrics");
    };

    websocket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === "metrics_update") {
        setMetrics(data.metrics);
        onMetricsUpdate(data.metrics);
      }
    };

    websocket.onerror = (err) => {
      console.error("WebSocket error:", err);
    };

    websocket.onclose = () => {
      console.log("WebSocket disconnected");
    };

    setWs(websocket);

    return () => {
      if (websocket.readyState === WebSocket.OPEN) {
        websocket.close();
      }
    };
  }, [isActive, onMetricsUpdate]);

  // Real-time detection loop
  React.useEffect(() => {
    if (!faceLandmarker || !poseLandmarker || !isActive || !ws) return;
    if (ws.readyState !== WebSocket.OPEN) return;

    let animationId;
    let lastTimestamp = 0;
    const targetFPS = 10; // Send data at 10fps to reduce bandwidth

    async function detectLoop() {
      if (videoRef.current && videoRef.current.readyState >= 2) {
        const now = performance.now();

        // Only process at target FPS
        if (now - lastTimestamp >= 1000 / targetFPS) {
          lastTimestamp = now;

          // Face detection
          const faceResult = faceLandmarker.detectForVideo(videoRef.current, now);

          // Pose detection
          const poseResult = poseLandmarker.detectForVideo(videoRef.current, now);

          // Extract landmark data
          const faceLandmarks = faceResult.faceLandmarks?.[0] || [];
          const poseLandmarks = poseResult.landmarks?.[0] || [];
          const blendshapes = {};

          if (faceResult.faceBlendshapes?.[0]?.categories) {
            for (const category of faceResult.faceBlendshapes[0].categories) {
              blendshapes[category.categoryName] = category.score;
            }
          }

          // Send data via WebSocket
          const frameData = {
            face: faceLandmarks.map(l => ({ x: l.x, y: l.y, z: l.z })),
            pose: poseLandmarks.map(l => ({ x: l.x, y: l.y, z: l.z })),
            blendshapes: blendshapes,
            timestamp: now
          };

          if (ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify(frameData));
          }

          // Draw landmarks on canvas
          drawLandmarks(canvasRef.current, faceLandmarks, poseLandmarks);
        }
      }

      animationId = requestAnimationFrame(detectLoop);
    }

    detectLoop();

    return () => {
      if (animationId) {
        cancelAnimationFrame(animationId);
      }
    };
  }, [faceLandmarker, poseLandmarker, isActive, ws]);

  // Cleanup on deactivation - stop recording and save video
  React.useEffect(() => {
    if (!isActive && videoRef.current) {
      // Stop MediaRecorder and get video blob
      if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
        mediaRecorderRef.current.onstop = () => {
          if (videoChunksRef.current.length > 0 && onVideoBlob) {
            const blob = new Blob(videoChunksRef.current, { type: 'video/webm' });
            onVideoBlob(blob);
          }
        };
        mediaRecorderRef.current.stop();
      }

      // Stop camera stream
      const stream = videoRef.current.srcObject;
      if (stream) {
        stream.getTracks().forEach(track => track.stop());
      }
      videoRef.current.srcObject = null;
    }
  }, [isActive, onVideoBlob]);

  return (
    <div className="camera-panel">
      {loading && <div className="camera-loading">正在初始化摄像头评分系统...</div>}
      {error && <div className="camera-error">{error}</div>}
      <div className="camera-video-container">
        <video ref={videoRef} width="320" height="240" muted playsInline />
        <canvas ref={canvasRef} width="320" height="240" />
      </div>
      <div className="metrics-display">
        <div className="metric-item">
          <span className="metric-label">姿态稳定性</span>
          <span className="metric-value">{metrics.poseStability}%</span>
        </div>
        <div className="metric-item">
          <span className="metric-label">眼神交流</span>
          <span className="metric-value">{metrics.eyeContact}%</span>
        </div>
        <div className="metric-item">
          <span className="metric-label">表情管理</span>
          <span className="metric-value">{metrics.expression}%</span>
        </div>
        <div className="metric-item">
          <span className="metric-label">手势配合</span>
          <span className="metric-value">{metrics.gesture}%</span>
        </div>
        <div className="metric-item overall">
          <span className="metric-label">综合评分</span>
          <span className="metric-value">{metrics.overall}%</span>
        </div>
      </div>
    </div>
  );
}

function drawLandmarks(canvas, faceLandmarks, poseLandmarks) {
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  // Draw face landmarks (simplified - key points only)
  if (faceLandmarks && faceLandmarks.length > 0) {
    ctx.fillStyle = "#00ff00";
    ctx.strokeStyle = "#00ff00";
    ctx.lineWidth = 1;

    // Draw iris points (468-477)
    for (let i = 468; i < 478 && i < faceLandmarks.length; i++) {
      const point = faceLandmarks[i];
      const x = point.x * canvas.width;
      const y = point.y * canvas.height;
      ctx.beginPath();
      ctx.arc(x, y, 2, 0, 2 * Math.PI);
      ctx.fill();
    }

    // Draw eye contour points
    const eyePoints = [33, 133, 362, 263]; // Left/right eye corners
    for (const idx of eyePoints) {
      if (idx < faceLandmarks.length) {
        const point = faceLandmarks[idx];
        const x = point.x * canvas.width;
        const y = point.y * canvas.height;
        ctx.beginPath();
        ctx.arc(x, y, 3, 0, 2 * Math.PI);
        ctx.fill();
      }
    }
  }

  // Draw pose landmarks (simplified - upper body only)
  if (poseLandmarks && poseLandmarks.length >= 13) {
    ctx.strokeStyle = "#ff6600";
    ctx.lineWidth = 2;

    // Draw shoulder line
    const leftShoulder = poseLandmarks[11];
    const rightShoulder = poseLandmarks[12];
    ctx.beginPath();
    ctx.moveTo(leftShoulder.x * canvas.width, leftShoulder.y * canvas.height);
    ctx.lineTo(rightShoulder.x * canvas.width, rightShoulder.y * canvas.height);
    ctx.stroke();

    // Draw shoulder points
    ctx.fillStyle = "#ff6600";
    for (const point of [leftShoulder, rightShoulder]) {
      ctx.beginPath();
      ctx.arc(point.x * canvas.width, point.y * canvas.height, 4, 0, 2 * Math.PI);
      ctx.fill();
    }

    // Draw wrist points (15, 16)
    if (poseLandmarks.length >= 17) {
      ctx.fillStyle = "#ff00ff";
      for (const idx of [15, 16]) {
        const point = poseLandmarks[idx];
        ctx.beginPath();
        ctx.arc(point.x * canvas.width, point.y * canvas.height, 3, 0, 2 * Math.PI);
        ctx.fill();
      }
    }
  }
}

// ============================================================================
// Interview Microphone Component - Speech Recognition + Audio Analysis
// ============================================================================

/**
 * Real-time speech recognition and voice quality analysis component.
 *
 * Uses Web Speech API (SpeechRecognition) for Chinese speech-to-text.
 * Uses AudioContext + AnalyserNode for voice quality metrics.
 */
function InterviewMicrophone({ onSpeechMetricsUpdate, onTranscriptUpdate, isActive }) {
  const [listening, setListening] = useState(false);
  const [error, setError] = useState("");
  const [speechMetrics, setSpeechMetrics] = useState({
    speechVolume: 0,
    speechRate: 0,
    speechPauses: 0,
    speechClarity: 0,
    speechOverall: 0,
  });
  const [interimText, setInterimText] = useState("");
  const recognitionRef = useRef(null);
  const audioContextRef = useRef(null);
  const analyserRef = useRef(null);
  const mediaStreamRef = useRef(null);
  const wordCountRef = useRef(0);
  const startTimeRef = useRef(null);
  const pauseCountRef = useRef(0);
  const lastSpeechTimeRef = useRef(null);

  // Initialize SpeechRecognition
  React.useEffect(() => {
    if (!isActive) return;

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setError("当前浏览器不支持语音识别，建议使用 Chrome");
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = "zh-CN";

    recognition.onstart = () => {
      setListening(true);
      startTimeRef.current = Date.now();
      wordCountRef.current = 0;
      pauseCountRef.current = 0;
      lastSpeechTimeRef.current = Date.now();
    };

    recognition.onresult = (event) => {
      let interim = "";
      let finalText = "";

      for (let i = event.resultIndex; i < event.results.length; i++) {
        const transcript = event.results[i][0].transcript;
        if (event.results[i].isFinal) {
          finalText += transcript;
          // Count Chinese words (characters) for rate calculation
          wordCountRef.current += transcript.replace(/\s/g, "").length;
        } else {
          interim += transcript;
        }
      }

      if (finalText) {
        onTranscriptUpdate(finalText, false); // append final text
        lastSpeechTimeRef.current = Date.now();
      }
      setInterimText(interim);
    };

    recognition.onspeechend = () => {
      const now = Date.now();
      const silenceDuration = (now - (lastSpeechTimeRef.current || now)) / 1000;
      if (silenceDuration > 1.5) {
        pauseCountRef.current++;
      }
    };

    recognition.onerror = (event) => {
      if (event.error === "not-allowed") {
        setError("麦克风权限被拒绝，请在浏览器设置中允许");
      } else if (event.error === "no-speech") {
        // No speech detected, restart
        try { recognition.stop(); } catch (e) {}
        setTimeout(() => {
          try { recognition.start(); } catch (e) {}
        }, 500);
      } else {
        setError("语音识别错误: " + event.error);
      }
    };

    recognition.onend = () => {
      setListening(false);
      // Auto-restart if still active
      if (isActive) {
        setTimeout(() => {
          try { recognition.start(); } catch (e) {}
        }, 300);
      }
    };

    try {
      recognition.start();
    } catch (e) {
      setError("语音启动失败: " + e.message);
    }

    recognitionRef.current = recognition;

    return () => {
      try { recognition.stop(); } catch (e) {}
    };
  }, [isActive, onTranscriptUpdate]);

  // Initialize AudioContext for voice quality analysis
  React.useEffect(() => {
    if (!isActive) return;

    async function initAudio() {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        mediaStreamRef.current = stream;

        const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        audioContextRef.current = audioCtx;
        const source = audioCtx.createMediaStreamSource(stream);
        const analyser = audioCtx.createAnalyser();
        analyser.fftSize = 256;
        source.connect(analyser);
        analyserRef.current = analyser;

        // Analyze audio levels in real-time
        const dataArray = new Uint8Array(analyser.frequencyBinCount);
        let volumeHistory = [];
        let clarityHistory = [];

        function analyzeAudio() {
          if (!isActive) return;
          analyser.getByteFrequencyData(dataArray);

          // Average volume level (0-100)
          const avg = dataArray.reduce((a, b) => a + b, 0) / dataArray.length;
          const volume = Math.min(100, Math.round((avg / 128) * 100));
          volumeHistory.push(volume);
          if (volumeHistory.length > 150) volumeHistory.shift();

          // Voice clarity: higher frequency distribution = clearer
          const highFreq = dataArray.slice(30).reduce((a, b) => a + b, 0) / (dataArray.length - 30);
          const lowFreq = dataArray.slice(0, 30).reduce((a, b) => a + b, 0) / 30;
          const clarity = lowFreq > 0 ? Math.min(100, Math.round((highFreq / lowFreq) * 50)) : 50;
          clarityHistory.push(clarity);
          if (clarityHistory.length > 150) clarityHistory.shift();

          // Calculate speech rate (chars per minute)
          const elapsed = (Date.now() - (startTimeRef.current || Date.now())) / 60000;
          const rate = elapsed > 0.1 ? Math.round(wordCountRef.current / elapsed) : 0;

          // Overall voice score
          const avgVolume = volumeHistory.reduce((a, b) => a + b, 0) / volumeHistory.length || 0;
          const avgClarity = clarityHistory.reduce((a, b) => a + b, 0) / clarityHistory.length || 0;
          const volumeScore = Math.min(100, Math.round(avgVolume * 1.2));
          const rateScore = rate >= 120 && rate <= 200 ? 90 : rate > 0 ? Math.max(30, 100 - Math.abs(rate - 160) * 0.3) : 0;
          const pauseScore = Math.max(0, Math.min(100, 100 - pauseCountRef.current * 8));
          const overall = Math.round(volumeScore * 0.25 + avgClarity * 0.25 + rateScore * 0.25 + pauseScore * 0.25);

          const metrics = {
            speechVolume: volumeScore,
            speechRate: rate,
            speechPauses: pauseCountRef.current,
            speechClarity: Math.round(avgClarity),
            speechOverall: overall,
          };

          setSpeechMetrics(metrics);
          onSpeechMetricsUpdate(metrics);

          requestAnimationFrame(analyzeAudio);
        }

        analyzeAudio();
      } catch (err) {
        if (err.name === "NotAllowedError" || err.name === "PermissionDeniedError") {
          setError("麦克风权限被拒绝，语音质量分析不可用");
        } else {
          setError("音频分析初始化失败: " + err.message);
        }
      }
    }

    initAudio();

    return () => {
      if (mediaStreamRef.current) {
        mediaStreamRef.current.getTracks().forEach((track) => track.stop());
      }
      if (audioContextRef.current) {
        audioContextRef.current.close();
      }
    };
  }, [isActive, onSpeechMetricsUpdate]);

  // Volume bar color
  const volumeColor = speechMetrics.speechVolume > 70 ? "var(--green)" : speechMetrics.speechVolume > 40 ? "var(--orange)" : "var(--muted)";

  return (
    <div className="mic-panel">
      <div className="mic-header">
        <span className={`mic-indicator ${listening ? "active" : ""}`} />
        <span className="mic-status">{listening ? "语音识别中..." : error || "语音识别已停止"}</span>
      </div>

      {/* Voice metrics display */}
      <div className="voice-metrics">
        <div className="voice-metric-item">
          <span className="voice-metric-label">音量</span>
          <div className="voice-metric-bar-container">
            <div className="voice-metric-bar" style={{ width: `${speechMetrics.speechVolume}%`, backgroundColor: volumeColor }} />
          </div>
          <span className="voice-metric-value">{speechMetrics.speechVolume}%</span>
        </div>
        <div className="voice-metric-item">
          <span className="voice-metric-label">语速</span>
          <span className="voice-metric-value">{speechMetrics.speechRate > 0 ? `${speechMetrics.speechRate}字/分` : "检测中"}</span>
        </div>
        <div className="voice-metric-item">
          <span className="voice-metric-label">停顿</span>
          <span className="voice-metric-value">{speechMetrics.speechPauses}次</span>
        </div>
        <div className="voice-metric-item">
          <span className="voice-metric-label">清晰度</span>
          <span className="voice-metric-value">{speechMetrics.speechClarity}%</span>
        </div>
        <div className="voice-metric-item overall">
          <span className="voice-metric-label">语音综合</span>
          <span className="voice-metric-value">{speechMetrics.speechOverall}%</span>
        </div>
      </div>

      {/* Interim transcript */}
      {interimText && <div className="interim-transcript">{interimText}</div>}
    </div>
  );
}

function InterviewPage({ state, runAction }) {
  const question = state.interviewQuestions[0];
  const [answer, setAnswer] = useState("");
  const [review, setReview] = useState(null);
  const [cameraActive, setCameraActive] = useState(false);
  const [micActive, setMicActive] = useState(false);
  const [videoMetrics, setVideoMetrics] = useState(null);
  const [videoBlob, setVideoBlob] = useState(null);
  const [speechMetrics, setSpeechMetrics] = useState(null);
  const [uploading, setUploading] = useState(false);

  // Handle video blob from camera
  const handleVideoBlob = React.useCallback((blob) => {
    setVideoBlob(blob);
  }, []);

  // Handle speech transcript from mic (append to answer)
  const handleTranscript = React.useCallback((text, isFinal) => {
    if (isFinal === false) {
      // Append final text chunks
      setAnswer((prev) => prev + text);
    }
  }, []);

  async function submit() {
    const record = await runAction(() => api.submitInterview({
      questionId: question?.id || 1,
      answerText: answer,
      durationSeconds: 180,
      videoMetrics: videoMetrics,
      speechMetrics: speechMetrics,
    }), "面试作答已提交");

    // Upload video if available
    if (videoBlob && record?.id) {
      setUploading(true);
      try {
        await api.uploadInterviewVideo(record.id, videoBlob);
      } catch (err) {
        console.warn("视频上传失败:", err.message);
      }
      setUploading(false);
    }

    const data = await runAction(() => api.reviewInterview(record.id), "面试评分已完成");
    setReview(data);
  }

  return (
    <div className="two-column wide-left">
      <Panel title="面试模拟" action={question?.question_type || "综合分析题"}>
        {question && (
          <div className="material-box">
            <strong>{question.title}</strong>
            <p>{question.content}</p>
          </div>
        )}

        {/* Toggle row: Camera + Microphone */}
        <div className="toggle-row">
          <label className="toggle-label">
            <input
              type="checkbox"
              checked={cameraActive}
              onChange={(e) => setCameraActive(e.target.checked)}
            />
            <span>📷 开启摄像头评分</span>
          </label>
          <label className="toggle-label">
            <input
              type="checkbox"
              checked={micActive}
              onChange={(e) => setMicActive(e.target.checked)}
            />
            <span>🎤 开启语音评分</span>
          </label>
        </div>

        {/* Camera component */}
        {cameraActive && (
          <InterviewCamera
            onMetricsUpdate={(m) => setVideoMetrics(m)}
            onVideoBlob={handleVideoBlob}
            isActive={cameraActive}
          />
        )}

        {/* Microphone component */}
        {micActive && (
          <InterviewMicrophone
            onSpeechMetricsUpdate={(m) => setSpeechMetrics(m)}
            onTranscriptUpdate={handleTranscript}
            isActive={micActive}
          />
        )}

        <label className="field">
          <span>作答内容 {micActive ? "(语音实时转写中...)" : ""}</span>
          <textarea rows={8} value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder="按总分总结构作答，注意群众视角和可执行措施。开启麦克风后语音会自动转为文字。" />
        </label>
        <button className="primary-button" disabled={!answer.trim() || uploading} onClick={submit}>
          {uploading ? "上传视频中..." : "提交并评分"}
        </button>
      </Panel>
      <Panel title="评分反馈" action="文本/语音/视频/综合">
        {review ? (
          <div className="review-box">
            <SummaryItem label="综合得分" value={review.finalScoreRange || review.scoreRange} />
            <SummaryItem label="文本评分" value={review.textScoreRange || review.scoreRange} />
            <SummaryItem label="语音评分" value={review.speechScoreRange || "未采集"} />
            <SummaryItem label="非语言评分" value={review.videoScoreRange || "未采集"} />

            {/* Speech metrics detail */}
            {review.speechMetrics && (
              <div className="video-metrics-box">
                <strong>语音表现分析</strong>
                <div className="metrics-details">
                  <div className="metric-row">
                    <span className="metric-label">音量水平</span>
                    <div className="metric-bar-container">
                      <div className="metric-bar" style={{ width: `${review.speechMetrics.speechVolume || 0}%` }} />
                      <span className="metric-number">{review.speechMetrics.speechVolume || 0}%</span>
                    </div>
                  </div>
                  <div className="metric-row">
                    <span className="metric-label">语速</span>
                    <div className="metric-bar-container">
                      <span className="metric-number">{review.speechMetrics.speechRate || 0} 字/分</span>
                    </div>
                  </div>
                  <div className="metric-row">
                    <span className="metric-label">停顿次数</span>
                    <div className="metric-bar-container">
                      <span className="metric-number">{review.speechMetrics.speechPauses || 0} 次</span>
                    </div>
                  </div>
                  <div className="metric-row">
                    <span className="metric-label">清晰度</span>
                    <div className="metric-bar-container">
                      <div className="metric-bar" style={{ width: `${review.speechMetrics.speechClarity || 0}%` }} />
                      <span className="metric-number">{review.speechMetrics.speechClarity || 0}%</span>
                    </div>
                  </div>
                  <div className="metric-row">
                    <span className="metric-label">语音综合</span>
                    <div className="metric-bar-container">
                      <div className="metric-bar" style={{ width: `${review.speechMetrics.speechOverall || 0}%` }} />
                      <span className="metric-number">{review.speechMetrics.speechOverall || 0}%</span>
                    </div>
                  </div>
                </div>
                {review.speechFeedback && <p className="video-feedback">{review.speechFeedback}</p>}
              </div>
            )}

            {/* Video metrics detail */}
            {review.videoMetrics && (
              <div className="video-metrics-box">
                <strong>非语言行为分析</strong>
                <div className="radar-chart-container">
                  <InterviewRadarChart data={[
                    { label: '姿态稳定性', value: review.videoMetrics.poseStability || 0 },
                    { label: '眼神交流', value: review.videoMetrics.eyeContact || 0 },
                    { label: '表情管理', value: review.videoMetrics.expression || 0 },
                    { label: '手势配合', value: review.videoMetrics.gesture || 0 },
                    { label: '综合表现', value: review.videoMetrics.overall || 0 },
                  ]} />
                </div>
                <div className="metrics-details">
                  <div className="metric-row">
                    <span className="metric-label">姿态稳定性</span>
                    <div className="metric-bar-container">
                      <div className="metric-bar" style={{ width: `${review.videoMetrics.poseStability || 0}%` }} />
                      <span className="metric-number">{review.videoMetrics.poseStability || 0}%</span>
                    </div>
                  </div>
                  <div className="metric-row">
                    <span className="metric-label">眼神交流</span>
                    <div className="metric-bar-container">
                      <div className="metric-bar" style={{ width: `${review.videoMetrics.eyeContact || 0}%` }} />
                      <span className="metric-number">{review.videoMetrics.eyeContact || 0}%</span>
                    </div>
                  </div>
                  <div className="metric-row">
                    <span className="metric-label">表情管理</span>
                    <div className="metric-bar-container">
                      <div className="metric-bar" style={{ width: `${review.videoMetrics.expression || 0}%` }} />
                      <span className="metric-number">{review.videoMetrics.expression || 0}%</span>
                    </div>
                  </div>
                  <div className="metric-row">
                    <span className="metric-label">手势配合</span>
                    <div className="metric-bar-container">
                      <div className="metric-bar" style={{ width: `${review.videoMetrics.gesture || 0}%` }} />
                      <span className="metric-number">{review.videoMetrics.gesture || 0}%</span>
                    </div>
                  </div>
                </div>
                {review.videoFeedback && <p className="video-feedback">{review.videoFeedback}</p>}
              </div>
            )}

            {/* AI Coach advice */}
            {review.coachAdvice && (
              <div className="coach-advice-box">
                <strong>AI教练建议</strong>
                <p>{review.coachAdvice}</p>
              </div>
            )}

            <SummaryItem label="核心问题" value={review.mainProblem} />
            <p>{review.improvementAdvice}</p>
            <div className="ai-box">{review.optimizedAnswer}</div>
          </div>
        ) : <Empty text="提交面试作答后会生成评分" />}
      </Panel>
      <Panel title="面试训练记录" action={`${state.interviewRecords.length} 条`}>
        <DataTable
          columns={["题型", "题目", "耗时", "得分", "作答摘要"]}
          rows={state.interviewRecords.map((item) => [
            item.question_type || "面试题",
            item.question_title || `题目 #${item.question_id}`,
            `${item.duration_seconds}s`,
            item.score_range || "待评分",
            item.answer_text,
          ])}
        />
      </Panel>
    </div>
  );
}

function ReviewsPage({ weeklyReview, runAction, refresh }) {
  const emptyForm = {
    reviewDate: new Date().toISOString().slice(0, 10),
    reviewType: "每日",
    completedTasks: "图推专项、申论素材、错题复盘",
    problems: "",
    adjustments: "",
    nextFocus: "",
  };
  const [form, setForm] = useState({ ...emptyForm });
  const [editingId, setEditingId] = useState(null);

  function update(key, value) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  function startEdit(item) {
    setEditingId(item.id);
    setForm({
      reviewDate: item.review_date || "",
      reviewType: item.review_type || "每日",
      completedTasks: item.completed_tasks || "",
      problems: item.problems || "",
      adjustments: item.adjustments || "",
      nextFocus: item.next_focus || "",
    });
  }

  function resetForm() {
    setEditingId(null);
    setForm({ ...emptyForm });
  }

  async function saveReview() {
    if (editingId) {
      await runAction(() => api.updateStudyReview(editingId, form), "复盘已更新");
    } else {
      await runAction(() => api.createStudyReview(form), "复盘已保存");
    }
    resetForm();
    refresh();
  }

  async function deleteReview(id) {
    if (window.confirm("确认删除这条复盘记录吗？")) {
      await runAction(() => api.deleteStudyReview(id), "复盘已删除");
      refresh();
    }
  }

  return (
    <div className="two-column wide-left">
      <Panel title={editingId ? "编辑学习复盘" : "提交学习复盘"} action="每日/每周">
        <FormGrid>
          <Field label="复盘日期" type="date" value={form.reviewDate} onChange={(value) => update("reviewDate", value)} />
          <Field label="复盘类型" value={form.reviewType} onChange={(value) => update("reviewType", value)} />
        </FormGrid>
        <label className="field">
          <span>已完成任务</span>
          <textarea rows={4} value={form.completedTasks} onChange={(e) => update("completedTasks", e.target.value)} />
        </label>
        <label className="field">
          <span>暴露问题</span>
          <textarea rows={4} value={form.problems} onChange={(e) => update("problems", e.target.value)} placeholder="例如：图推第一眼方向判断不稳，申论漏掉群众参与。" />
        </label>
        <label className="field">
          <span>调整方案</span>
          <textarea rows={4} value={form.adjustments} onChange={(e) => update("adjustments", e.target.value)} placeholder="例如：明天先做 10 道构图法，再做 10 道黑白叠加。" />
        </label>
        <label className="field">
          <span>下一步重点</span>
          <textarea rows={3} value={form.nextFocus} onChange={(e) => update("nextFocus", e.target.value)} />
        </label>
        <div className="button-row">
          <button className="primary-button" onClick={saveReview}>{editingId ? "保存修改" : "保存复盘"}</button>
          {editingId && <button className="ghost-button" onClick={resetForm}>取消编辑</button>}
        </div>
      </Panel>

      <Panel title="周复盘摘要" action={`${weeklyReview.records?.length || 0} 条`}>
        <p className="coach-brief">{weeklyReview.summary || "保存复盘后，这里会汇总最近一周的训练问题。"}</p>
        <div className="compact-list">
          {(weeklyReview.records || []).map((item) => (
            <div className="list-row" key={item.id}>
              <div>
                <strong>{item.review_date} · {item.review_type}</strong>
                <span>{item.problems || item.completed_tasks || "暂无详细内容"}</span>
              </div>
              <div className="inline-actions">
                <button className="mini-button" onClick={() => startEdit(item)}>编辑</button>
                <button className="mini-button danger" onClick={() => deleteReview(item.id)}>删除</button>
              </div>
            </div>
          ))}
        </div>
      </Panel>
    </div>
  );
}

function KnowledgePage({ knowledgeItems, knowledgeCategories, runAction, refresh, isAdmin }) {
  const [selectedCategory, setSelectedCategory] = useState("");
  const [keyword, setKeyword] = useState("");
  const [detailItem, setDetailItem] = useState(null);
  const [showAddForm, setShowAddForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState({
    title: "",
    category: "行测",
    content: "",
    tags: "",
    difficulty: "中等",
    examFrequency: "中频",
  });

  const filteredItems = knowledgeItems.filter((item) => {
    if (selectedCategory && item.category !== selectedCategory) return false;
    if (keyword && !item.title.includes(keyword) && !item.content.includes(keyword)) return false;
    return true;
  });

  function updateForm(key, value) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  function startEdit(item) {
    setEditingId(item.id);
    setShowAddForm(true);
    setForm({
      title: item.title || "",
      category: item.category || "行测",
      content: item.content || "",
      tags: (item.tags || []).join(", "),
      difficulty: item.difficulty || "中等",
      examFrequency: item.exam_frequency || "中频",
    });
  }

  function resetForm() {
    setEditingId(null);
    setShowAddForm(false);
    setForm({
      title: "",
      category: "行测",
      content: "",
      tags: "",
      difficulty: "中等",
      examFrequency: "中频",
    });
  }

  async function saveKnowledge() {
    const payload = {
      title: form.title,
      category: form.category,
      content: form.content,
      tags: form.tags ? form.tags.split(",").map((t) => t.trim()) : [],
      difficulty: form.difficulty,
      examFrequency: form.examFrequency,
    };
    if (editingId) {
      await runAction(() => api.updateKnowledgeItem(editingId, payload), "知识条目已更新");
    } else {
      await runAction(() => api.createKnowledgeItem(payload), "知识条目已新增");
    }
    resetForm();
    refresh();
  }

  async function deleteKnowledge(id) {
    if (window.confirm("确认删除这条知识条目吗？")) {
      await runAction(() => api.deleteKnowledgeItem(id), "知识条目已删除");
      refresh();
    }
  }

  async function loadDetail(id) {
    const item = await runAction(() => api.getKnowledgeItem(id), "知识条目已加载");
    setDetailItem(item);
  }

  return (
    <div className="two-column wide-left">
      <Panel title="知识库筛选" action={`${filteredItems.length} 条资料`}>
        <FormGrid>
          <Field label="分类" value={selectedCategory} onChange={setSelectedCategory} />
          <Field label="关键词" value={keyword} onChange={setKeyword} />
        </FormGrid>
        <div className="category-tags">
          {knowledgeCategories.map((cat) => (
            <button
              key={cat.key}
              className={`category-tag ${selectedCategory === cat.key ? "active" : ""}`}
              onClick={() => setSelectedCategory(selectedCategory === cat.key ? "" : cat.key)}
            >
              {cat.label} ({cat.count})
            </button>
          ))}
        </div>
        <div className="button-row">
          <button className="ghost-button" onClick={() => { setSelectedCategory(""); setKeyword(""); setDetailItem(null); }}>
            重置筛选
          </button>
          {isAdmin && (
            <button className="primary-button" onClick={() => setShowAddForm(!showAddForm)}>
              {showAddForm ? "关闭表单" : "新增条目"}
            </button>
          )}
        </div>
        {isAdmin && showAddForm && (
          <div className="add-form-section">
            <h4>{editingId ? "编辑知识条目" : "新增知识条目"}</h4>
            <FormGrid>
              <Field label="标题" value={form.title} onChange={(v) => updateForm("title", v)} />
              <Field label="分类" value={form.category} onChange={(v) => updateForm("category", v)} />
              <Field label="难度" value={form.difficulty} onChange={(v) => updateForm("difficulty", v)} />
              <Field label="考频" value={form.examFrequency} onChange={(v) => updateForm("examFrequency", v)} />
            </FormGrid>
            <label className="field">
              <span>内容</span>
              <textarea rows={6} value={form.content} onChange={(e) => updateForm("content", e.target.value)} />
            </label>
            <label className="field">
              <span>标签（逗号分隔）</span>
              <input value={form.tags} onChange={(e) => updateForm("tags", e.target.value)} />
            </label>
            <div className="button-row">
              <button className="primary-button" onClick={saveKnowledge}>{editingId ? "保存修改" : "保存条目"}</button>
              {editingId && <button className="ghost-button" onClick={resetForm}>取消编辑</button>}
            </div>
          </div>
        )}
      </Panel>

      {detailItem && (
        <Panel title={detailItem.title} action={detailItem.category}>
          <div className="knowledge-detail">
            <div className="knowledge-meta">
              <span className="tag">{detailItem.category}</span>
              {detailItem.module && <span className="tag">{detailItem.module}</span>}
              {detailItem.content_type === "attachment" && <span className="tag">附件</span>}
            </div>
            <div className="knowledge-content">
              {detailItem.content_type === "markdown" ? (
                <pre className="knowledge-markdown">{detailItem.content}</pre>
              ) : (
                <p>{detailItem.content}</p>
              )}
            </div>
            {detailItem.attachment_path && (
              <div className="knowledge-attachment">
                <strong>附件：</strong>
                <a href={`/static/attachments/${detailItem.attachment_path}`} target="_blank" rel="noopener noreferrer">
                  {detailItem.attachment_path}
                </a>
              </div>
            )}
            {(detailItem.tags || []).length > 0 && (
              <div className="knowledge-tags">
                <strong>标签：</strong>
                {(detailItem.tags || []).map((tag, index) => (
                  <span key={index} className="tag">{tag}</span>
                ))}
              </div>
            )}
            <div className="button-row">
              <button className="ghost-button" onClick={() => setDetailItem(null)}>返回列表</button>
              {isAdmin && (
                <>
                  <button className="mini-button" onClick={() => { setDetailItem(null); startEdit(detailItem); }}>编辑</button>
                  <button className="mini-button danger" onClick={() => deleteKnowledge(detailItem.id)}>删除</button>
                </>
              )}
            </div>
          </div>
        </Panel>
      )}

      <Panel title="知识条目" action={`${filteredItems.length} 条`}>
        {filteredItems.length ? (
          <div className="card-grid">
            {filteredItems.slice(0, 20).map((item) => (
              <article className="material-card knowledge-card" key={item.id}>
                <div>
                  <span className="tag">{item.category}</span>
                  <h3>{item.title}</h3>
                  <p className="knowledge-excerpt">{item.content.slice(0, 150)}...</p>
                  {item.module && <small className="knowledge-module">{item.module}</small>}
                </div>
                <div className="inline-actions">
                  <button className="mini-button" onClick={() => loadDetail(item.id)}>查看详情</button>
                  {isAdmin && (
                    <>
                      <button className="mini-button" onClick={() => startEdit(item)}>编辑</button>
                      <button className="mini-button danger" onClick={() => deleteKnowledge(item.id)}>删除</button>
                    </>
                  )}
                </div>
              </article>
            ))}
          </div>
        ) : (
          <Empty text="暂无匹配的知识条目，请调整筛选条件或运行导入脚本添加资料。" />
        )}
      </Panel>
    </div>
  );
}

function CoachPage({ plan, ability, adminUsers, runAction }) {
  const [message, setMessage] = useState("我最近图推总是错，今天应该怎么练？");
  const [reply, setReply] = useState("");

  async function downloadBackup() {
    const data = await runAction(api.exportSystemData, "系统数据备份已生成");
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `exam-review-backup-${new Date().toISOString().slice(0, 10)}.json`;
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="two-column wide-left">
      <Panel title="AI 智能教练" action="每日建议">
        <label className="field">
          <span>向教练提问</span>
          <textarea rows={5} value={message} onChange={(e) => setMessage(e.target.value)} />
        </label>
        <button className="primary-button" onClick={async () => {
          const data = await runAction(() => api.coachChat({ scene: "学习教练", message }), "AI 教练已回复");
          setReply(data.reply);
        }}>发送问题</button>
        {reply && <div className="ai-box">{reply}</div>}
      </Panel>

      <Panel title="今日执行框架" action={plan.completion_status}>
        <div className="task-list">
          {(plan.tasks || []).map((task, index) => (
            <div className="task-row readonly" key={`${task.title}-${index}`}>
              <span>{task.title}</span>
              <small>{task.module}</small>
            </div>
          ))}
        </div>
      </Panel>

      <Panel title="优先补强" action="画像">
        <p className="coach-brief">{ability?.prioritySuggestions || "先完成错题复盘，再做薄弱模块限时训练。"}</p>
      </Panel>

      <Panel title="系统数据备份" action="JSON 导出">
        <p className="coach-brief">
          导出当前档案、岗位、公告、训练记录、素材、模考、面试、专业科目和学习复盘数据；AI 日志只导出摘要。
        </p>
        <button className="ghost-button" onClick={downloadBackup}>下载备份 JSON</button>
      </Panel>

      <Panel title="管理员用户列表" action={`${adminUsers.length} 个账号`}>
        {adminUsers.length ? (
          <DataTable
            columns={["用户", "邮箱", "角色", "状态"]}
            rows={adminUsers.map((item) => [
              item.username,
              item.email,
              item.role,
              item.is_active ? "启用" : "停用",
            ])}
          />
        ) : (
          <Empty text="管理员账号登录后可查看用户列表" />
        )}
      </Panel>
    </div>
  );
}

function Panel({ title, action, children }) {
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>{title}</h2>
        {action && <span>{action}</span>}
      </div>
      {children}
    </section>
  );
}

function FormGrid({ children }) {
  return <div className="form-grid">{children}</div>;
}

function Field({ label, value, onChange, type = "text" }) {
  return (
    <label className="field">
      <span>{label}</span>
      <input type={type} value={value ?? ""} onChange={(event) => onChange(event.target.value)} />
    </label>
  );
}

function SummaryItem({ label, value }) {
  return (
    <div className="summary-item">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function Progress({ label, value }) {
  return (
    <div className="progress-row">
      <div>
        <span>{label}</span>
        <strong>{value}%</strong>
      </div>
      <div className="progress-track">
        <i style={{ width: `${value}%` }} />
      </div>
    </div>
  );
}

function DataTable({ columns, rows }) {
  if (!rows.length) return <Empty text="暂无数据" />;
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {columns.map((column) => <th key={column}>{column}</th>)}
            {rows.some((row) => row.length > columns.length) && <th>操作</th>}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, rowIndex) => (
            <tr key={rowIndex}>
              {row.map((cell, cellIndex) => <td key={cellIndex}>{cell}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Empty({ text }) {
  return <div className="empty">{text}</div>;
}

/**
 * 数据可视化页面组件
 */
function VisualizationPage() {
  const [stats, setStats] = useState(null);
  const [trend, setTrend] = useState(null);
  const [moduleStats, setModuleStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadStats() {
      setLoading(true);
      setError("");
      try {
        const [knowledgeStats, learningTrend, questionStats, xingceModuleStats] = await Promise.all([
          api.getKnowledgeStats(),
          api.getLearningTrend(30),
          api.getQuestionBankStats(),
          api.getXingceModuleStats().catch(() => null)
        ]);
        setStats(knowledgeStats);
        setTrend(learningTrend);
        setModuleStats(xingceModuleStats);
        setLoading(false);
      } catch (err) {
        setError(err.message || "加载统计数据失败");
        setLoading(false);
      }
    }
    loadStats();
  }, []);

  if (loading) {
    return (
      <section className="page">
        <div className="page-header">
          <h2>数据看板</h2>
        </div>
        <div className="loading-text">正在加载统计数据...</div>
      </section>
    );
  }

  if (error) {
    return (
      <section className="page">
        <div className="page-header">
          <h2>数据看板</h2>
        </div>
        <div className="empty">{error}</div>
      </section>
    );
  }

  return (
    <section className="page">
      <div className="page-header">
        <h2>数据看板</h2>
        <p>学习统计与数据分析（ECharts 增强版）</p>
      </div>

      <DataDashboard stats={stats} trend={trend} moduleStats={moduleStats} />
    </section>
  );
}

// ============================================================================
// Question Import Page
// ============================================================================

function ImportPage({ runAction }) {
  const [importType, setImportType] = useState("xingce");
  const [importFormat, setImportFormat] = useState("json");
  const [file, setFile] = useState(null);
  const [jsonText, setJsonText] = useState("");
  const [template, setTemplate] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const typeOptions = [
    { value: "xingce", label: "行测题目" },
    { value: "shenlun", label: "申论题目" },
    { value: "interview", label: "面试题目" },
    { value: "professional", label: "专业科目题目" },
    { value: "politics", label: "时政热点" },
  ];

  async function loadTemplate() {
    setError("");
    try {
      const data = await runAction(() => api.getImportTemplate(importType), "导入模板已加载");
      setTemplate(data);
      setJsonText(JSON.stringify([data.example], null, 2));
    } catch (err) {
      setError("获取模板失败: " + err.message);
    }
  }

  useEffect(() => {
    loadTemplate();
  }, [importType]);

  function handleFileChange(event) {
    const selectedFile = event.target.files?.[0];
    if (selectedFile) {
      setFile(selectedFile);
      setError("");
      setResult(null);
    }
  }

  async function handleImport() {
    setLoading(true);
    setError("");
    setResult(null);

    try {
      if (importFormat === "file") {
        if (!file) {
          throw new Error("请选择文件");
        }
        const data = await runAction(() => api.importQuestionsFile(importType, file), "题库文件已导入");
        setResult(data);
      } else {
        if (!jsonText.trim()) {
          throw new Error("请输入 JSON 数据");
        }
        const questions = JSON.parse(jsonText);
        const data = await runAction(() => api.importQuestionsJson({ type: importType, questions }), "JSON 题库已导入");
        setResult(data);
      }
    } catch (err) {
      setError(err.message || "导入失败");
    } finally {
      setLoading(false);
    }
  }

  function downloadTemplateFile() {
    if (!template) return;
    const content = JSON.stringify([template.example], null, 2);
    const blob = new Blob([content], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${importType}_template.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <section className="page">
      <header className="page-header">
        <h2>题库批量导入</h2>
        <p>支持 JSON (.json)、Excel (.xlsx)、Word (.docx)、PDF (.pdf) 格式导入题库</p>
      </header>

      <div className="import-container">
        {/* Type Selection */}
        <div className="form-group">
          <label>题目类型</label>
          <select value={importType} onChange={(e) => setImportType(e.target.value)}>
            {typeOptions.map((opt) => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
        </div>

        {/* Format Selection */}
        <div className="form-group">
          <label>导入方式</label>
          <div className="radio-group">
            <label className="radio-label">
              <input
                type="radio"
                name="format"
                value="json"
                checked={importFormat === "json"}
                onChange={(e) => setImportFormat(e.target.value)}
              />
              <span>JSON 文本</span>
            </label>
            <label className="radio-label">
              <input
                type="radio"
                name="format"
                value="file"
                checked={importFormat === "file"}
                onChange={(e) => setImportFormat(e.target.value)}
              />
              <span>文件上传</span>
            </label>
          </div>
        </div>

        {/* Template Display */}
        {template && (
          <div className="template-section">
            <h3>字段说明</h3>
            <div className="template-info">
              <div className="template-field-group">
                <strong>必填字段:</strong>
                <span>{template.requiredFields.join(", ")}</span>
              </div>
              {template.optionalFields?.length > 0 && (
                <div className="template-field-group">
                  <strong>可选字段:</strong>
                  <span>{template.optionalFields.join(", ")}</span>
                </div>
              )}
              {template.jsonFields?.length > 0 && (
                <div className="template-field-group">
                  <strong>JSON 字段:</strong>
                  <span>{template.jsonFields.join(", ")} (需为数组或 JSON 字符串)</span>
                </div>
              )}
            </div>
            <button className="btn btn-secondary" onClick={downloadTemplateFile}>
              下载模板文件
            </button>
          </div>
        )}

        {/* Import Content */}
        {importFormat === "json" ? (
          <div className="form-group">
            <label>JSON 数据</label>
            <textarea
              className="json-input"
              value={jsonText}
              onChange={(e) => setJsonText(e.target.value)}
              placeholder="输入 JSON 数组，每项为一道题目..."
              rows={12}
            />
          </div>
        ) : (
          <div className="form-group">
            <label>选择文件</label>
            <input
              type="file"
              accept=".json,.xlsx,.xls,.docx,.pdf"
              onChange={handleFileChange}
              className="file-input"
            />
            {file && (
              <div className="file-info">
                已选择: <strong>{file.name}</strong> ({(file.size / 1024).toFixed(1)} KB)
                <span className="file-type-tag">
                  {file.name.endsWith(".docx") ? " Word" : file.name.endsWith(".pdf") ? " PDF" : file.name.endsWith(".xlsx") || file.name.endsWith(".xls") ? " Excel" : " JSON"}
                </span>
              </div>
            )}
          </div>
        )}

        {/* Error Display */}
        {error && (
          <div className="error-message">
            {error}
          </div>
        )}

        {/* Result Display */}
        {result && (
          <div className="import-result">
            <h3>导入结果</h3>
            <div className="result-stats">
              <div className="stat-item success">
                <span>成功导入</span>
                <strong>{result.imported}</strong>
              </div>
              <div className="stat-item warning">
                <span>跳过</span>
                <strong>{result.skipped}</strong>
              </div>
              <div className="stat-item">
                <span>总计</span>
                <strong>{result.total}</strong>
              </div>
            </div>
            {result.errors?.length > 0 && (
              <div className="error-list">
                <h4>错误详情</h4>
                <ul>
                  {result.errors.map((err, i) => (
                    <li key={i}>{err}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {/* Import Button */}
        <button
          className="btn btn-primary"
          onClick={handleImport}
          disabled={loading}
        >
          {loading ? "导入中..." : "开始导入"}
        </button>
      </div>
    </section>
  );
}

export default App;
