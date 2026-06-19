const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8000/api/v1";
const AUTH_STORAGE_KEY = "exam-review-auth";

export function getStoredAuth() {
  try {
    return JSON.parse(localStorage.getItem(AUTH_STORAGE_KEY) || "null");
  } catch (error) {
    return null;
  }
}

export function setStoredAuth(auth) {
  localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(auth));
}

export function clearStoredAuth() {
  localStorage.removeItem(AUTH_STORAGE_KEY);
}

async function request(path, options = {}) {
  const token = getStoredAuth()?.token;
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
    ...options,
  });

  const parseErrorMessage = async () => {
    const text = await response.text();
    if (!text) return `请求失败：${response.status}`;
    try {
      const payload = JSON.parse(text);
      return payload.message || payload.detail || text;
    } catch (error) {
      return text;
    }
  };

  if (!response.ok) {
    if (response.status === 401) {
      clearStoredAuth();
    }
    throw new Error(await parseErrorMessage());
  }

  const payload = await response.json();
  if (payload.code !== 200) {
    throw new Error(payload.message || "接口返回异常");
  }
  return payload.data;
}

export const api = {
  health: () => request("/health"),
  login: (data) => request("/auth/login", { method: "POST", body: JSON.stringify(data) }),
  register: (data) => request("/auth/register", { method: "POST", body: JSON.stringify(data) }),
  me: () => request("/auth/me"),
  logout: () => request("/auth/logout", { method: "POST", body: JSON.stringify({}) }),
  dashboard: () => request("/dashboard"),
  getProfile: () => request("/user/profile"),
  saveProfile: (data) => request("/user/profile", { method: "PUT", body: JSON.stringify(data) }),
  abilityProfile: () => request("/user/ability-profile"),
  listPositions: () => request("/positions?pageNum=1&pageSize=50"),
  createPosition: (data) => request("/positions", { method: "POST", body: JSON.stringify(data) }),
  updatePosition: (id, data) => request(`/positions/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deletePosition: (id) => request(`/positions/${id}`, { method: "DELETE" }),
  analyzePosition: (id) => request(`/positions/${id}/analyze`, { method: "POST", body: JSON.stringify({}) }),
  listAnnouncements: () => request("/announcements?pageNum=1&pageSize=50"),
  listAnnouncementReminders: () => request("/announcements/reminders?futureDays=30"),
  createAnnouncement: (data) => request("/announcements", { method: "POST", body: JSON.stringify(data) }),
  updateAnnouncement: (id, data) => request(`/announcements/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteAnnouncement: (id) => request(`/announcements/${id}`, { method: "DELETE" }),
  listXingceQuestions: () => request("/xingce/questions?pageNum=1&pageSize=50"),
  listXingceRecords: () => request("/xingce/practice-records?pageNum=1&pageSize=50"),
  submitXingceRecord: (data) => request("/xingce/practice-records", { method: "POST", body: JSON.stringify(data) }),
  explainXingce: (id) => request(`/xingce/questions/${id}/ai-explain`, { method: "POST", body: JSON.stringify({}) }),
  listErrors: () => request("/xingce/error-reviews?pageNum=1&pageSize=50"),
  createError: (data) => request("/xingce/error-reviews", { method: "POST", body: JSON.stringify(data) }),
  listShenlunQuestions: () => request("/shenlun/questions?pageNum=1&pageSize=20"),
  listShenlunAnswers: () => request("/shenlun/answers?pageNum=1&pageSize=50"),
  submitShenlunAnswer: (data) => request("/shenlun/answers", { method: "POST", body: JSON.stringify(data) }),
  reviewShenlun: (id) => request(`/shenlun/answers/${id}/ai-review`, { method: "POST", body: JSON.stringify({}) }),
  listMaterials: () => request("/materials?pageNum=1&pageSize=50"),
  createMaterial: (data) => request("/materials", { method: "POST", body: JSON.stringify(data) }),
  updateMaterial: (id, data) => request(`/materials/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteMaterial: (id) => request(`/materials/${id}`, { method: "DELETE" }),
  toggleMaterial: (id) => request(`/materials/${id}/favorite`, { method: "PATCH", body: JSON.stringify({}) }),
  listHotspots: () => request("/politics-hotspots?pageNum=1&pageSize=50"),
  createHotspot: (data) => request("/politics-hotspots", { method: "POST", body: JSON.stringify(data) }),
  updateHotspot: (id, data) => request(`/politics-hotspots/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteHotspot: (id) => request(`/politics-hotspots/${id}`, { method: "DELETE" }),
  interpretHotspot: (data) => request("/politics-hotspots/ai-interpret", { method: "POST", body: JSON.stringify(data) }),
  listMocks: () => request("/mock-exams?pageNum=1&pageSize=50"),
  createMock: (data) => request("/mock-exams", { method: "POST", body: JSON.stringify(data) }),
  mockReport: (id) => request(`/mock-exams/${id}/report`),
  reviewMock: (id) => request(`/mock-exams/${id}/ai-review`, { method: "POST", body: JSON.stringify({}) }),
  listInterviewQuestions: () => request("/interview/questions?pageNum=1&pageSize=20"),
  listInterviewRecords: () => request("/interview/practice-records?pageNum=1&pageSize=50"),
  submitInterview: (data) => request("/interview/practice-records", {
    method: "POST",
    body: JSON.stringify({
      questionId: data.questionId || data.question_id,
      answerText: data.answerText || data.answer_text,
      durationSeconds: data.durationSeconds || data.duration_seconds || 180,
      videoMetrics: data.videoMetrics || data.video_metrics || null,
      speechMetrics: data.speechMetrics || data.speech_metrics || null,
    }),
  }),
  reviewInterview: (id) => request(`/interview/practice-records/${id}/ai-review`, { method: "POST", body: JSON.stringify({}) }),
  uploadInterviewVideo: async (recordId, videoBlob) => {
    const formData = new FormData();
    formData.append("video", videoBlob, "interview.webm");
    const token = getStoredAuth()?.token;
    const response = await fetch(`${API_BASE}/interview/videos/${recordId}`, {
      method: "POST",
      headers: {
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: formData,
    });
    if (!response.ok) {
      throw new Error("视频上传失败");
    }
    const payload = await response.json();
    return payload.data;
  },
  getInterviewVideo: (recordId) => request(`/interview/videos/${recordId}`),
  getInterviewHistoryStats: () => request("/interview/history-stats"),
  listProfessionalQuestions: () => request("/professional/questions?pageNum=1&pageSize=50"),
  createProfessionalQuestion: (data) => request("/professional/questions", { method: "POST", body: JSON.stringify(data) }),
  submitProfessionalRecord: (data) => request("/professional/practice-records", { method: "POST", body: JSON.stringify(data) }),
  listProfessionalRecords: () => request("/professional/practice-records?pageNum=1&pageSize=50"),
  listProfessionalNotes: () => request("/professional/notes?pageNum=1&pageSize=50"),
  createProfessionalNote: (data) => request("/professional/notes", { method: "POST", body: JSON.stringify(data) }),
  explainProfessional: (id) => request(`/professional/questions/${id}/ai-explain`, { method: "POST", body: JSON.stringify({}) }),
  todayPlan: () => request("/study-plans/today"),
  generatePlan: () => request("/study-plans/ai-generate", { method: "POST", body: JSON.stringify({}) }),
  updatePlanStatus: (id, data) => request(`/study-plans/${id}/status`, { method: "PATCH", body: JSON.stringify(data) }),
  createStudyReview: (data) => request("/study-reviews", { method: "POST", body: JSON.stringify(data) }),
  listStudyReviews: (pageNum, pageSize) => request(`/study-reviews?pageNum=${pageNum || 1}&pageSize=${pageSize || 20}`),
  updateStudyReview: (id, data) => request(`/study-reviews/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteStudyReview: (id) => request(`/study-reviews/${id}`, { method: "DELETE" }),
  weeklyReview: () => request("/study-reviews/weekly"),
  todayAdvice: () => request("/ai-coach/today-advice"),
  coachChat: (data) => request("/ai-coach/chat", { method: "POST", body: JSON.stringify(data) }),
  exportSystemData: () => request("/system/export"),
  adminUsers: () => request("/admin/users"),
  // 知识库接口
  listKnowledgeItems: (category, keyword) => {
    const params = new URLSearchParams();
    if (category) params.append("category", category);
    if (keyword) params.append("keyword", keyword);
    params.append("pageNum", "1");
    params.append("pageSize", "50");
    return request(`/knowledge/items?${params.toString()}`);
  },
  getKnowledgeItem: (id) => request(`/knowledge/items/${id}`),
  createKnowledgeItem: (data) => request("/knowledge/items", { method: "POST", body: JSON.stringify(data) }),
  updateKnowledgeItem: (id, data) => request(`/knowledge/items/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteKnowledgeItem: (id) => request(`/knowledge/items/${id}`, { method: "DELETE" }),
  listKnowledgeCategories: () => request("/knowledge/categories"),
  // 数据可视化统计接口
  getKnowledgeStats: () => request("/knowledge/stats"),
  getLearningTrend: (days) => request(`/learning/trend?days=${days || 30}`),
  getXingceModuleStats: () => request("/xingce/module-stats"),
  // 题库统计接口
  getQuestionBankStats: () => request("/questions/stats"),
  // 题库导入接口
  getImportTemplate: (type) => request(`/import/template?type=${type}`),
  importQuestionsFile: async (type, file) => {
    const formData = new FormData();
    formData.append("file", file);
    const token = getStoredAuth()?.token;
    const response = await fetch(`${API_BASE}/import/questions?type=${type}`, {
      method: "POST",
      headers: {
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: formData,
    });
    if (!response.ok) {
      const text = await response.text();
      throw new Error(text || "导入失败");
    }
    const payload = await response.json();
    return payload.data;
  },
  importQuestionsJson: (data) => request("/import/questions/json", { method: "POST", body: JSON.stringify(data) }),
};

export const fallbackData = {
  dashboard: {
    positions: 1,
    announcements: 1,
    upcomingReminders: 0,
    materials: 2,
    xingceRecords: 0,
    xingceAccuracy: 0,
    shenlunAnswers: 0,
    mockExams: 0,
    professionalQuestions: 2,
    professionalRecords: 0,
    studyReviews: 0,
    today: new Date().toISOString().slice(0, 10),
  },
  profile: {
    target_exam: "省考",
    target_region: "山东",
    target_position_direction: "综合管理 / 基层治理方向",
    current_stage: "强化刷题",
    daily_study_minutes: 180,
    current_xingce_level: "中等，图推稳定性不足",
    current_shenlun_level: "偏弱，需要建立素材库和答题框架",
    need_professional_subject: 0,
    entered_interview: 0,
  },
  plan: {
    id: 0,
    tasks: [
      { title: "图推专项 20 题", module: "行测", done: false },
      { title: "逻辑判断 10 题", module: "行测", done: false },
      { title: "资料分析 10 题", module: "行测", done: false },
      { title: "申论素材 1 条", module: "申论", done: false },
      { title: "错题复盘 20 分钟", module: "复盘", done: false },
    ],
    ai_suggestion: "后端未启动时，前端使用本地预览数据。启动 FastAPI 后会自动读取真实数据。",
    completion_status: "进行中",
  },
};
