from __future__ import annotations

import hashlib
import secrets
import re
import numpy as np
from collections import deque
from datetime import date, datetime, timedelta
from typing import Any

from fastapi import Body, Depends, Header, FastAPI, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from .ai_service import build_review_payload, call_deepseek, call_deepseek_json, generate_interview_coach_advice
from .database import (
    decode_json,
    encode_json,
    get_connection,
    hash_password,
    init_db,
    now_text,
    row_to_dict,
    rows_to_dicts,
    seed_db,
    today_text,
    verify_password,
)


app = FastAPI(title="公考全流程智能复习系统 API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class FlexiblePayload(BaseModel):
    """兼容前端 camelCase 和后端 snake_case 的请求体基类。"""

    model_config = ConfigDict(populate_by_name=True, extra="allow")

    def to_payload(self, exclude_unset: bool = True) -> dict[str, Any]:
        return self.model_dump(exclude_unset=exclude_unset)


class RegisterPayload(FlexiblePayload):
    username: str = ""
    email: str = ""
    password: str = ""


class LoginPayload(FlexiblePayload):
    account: str | None = None
    email: str | None = None
    username: str | None = None
    password: str = ""


class ProfilePayload(FlexiblePayload):
    target_exam: str | None = Field(default=None, alias="targetExam")
    target_region: str | None = Field(default=None, alias="targetRegion")
    target_position_direction: str | None = Field(default=None, alias="targetPositionDirection")
    current_stage: str | None = Field(default=None, alias="currentStage")
    daily_study_minutes: int | None = Field(default=None, alias="dailyStudyMinutes")
    current_xingce_level: str | None = Field(default=None, alias="currentXingceLevel")
    current_shenlun_level: str | None = Field(default=None, alias="currentShenlunLevel")
    need_professional_subject: bool | int | None = Field(default=None, alias="needProfessionalSubject")
    entered_interview: bool | int | None = Field(default=None, alias="enteredInterview")


class PositionPayload(FlexiblePayload):
    exam_name: str | None = Field(default=None, alias="examName")
    recruit_unit: str | None = Field(default=None, alias="recruitUnit")
    position_name: str | None = Field(default=None, alias="positionName")
    recruit_count: int | None = Field(default=None, alias="recruitCount")
    education_requirement: str | None = Field(default=None, alias="educationRequirement")
    major_requirement: str | None = Field(default=None, alias="majorRequirement")
    political_requirement: str | None = Field(default=None, alias="politicalRequirement")
    grassroots_requirement: str | None = Field(default=None, alias="grassrootsRequirement")
    fresh_graduate_only: bool | int | None = Field(default=None, alias="freshGraduateOnly")
    need_professional_subject: bool | int | None = Field(default=None, alias="needProfessionalSubject")
    previous_interview_score: float | None = Field(default=None, alias="previousInterviewScore")
    previous_competition_ratio: str | None = Field(default=None, alias="previousCompetitionRatio")
    match_result: str | None = Field(default=None, alias="matchResult")
    match_reason: str | None = Field(default=None, alias="matchReason")
    announcement_date: str | None = Field(default=None, alias="announcementDate")
    registration_end: str | None = Field(default=None, alias="registrationEnd")
    written_exam_date: str | None = Field(default=None, alias="writtenExamDate")


class MaterialPayload(FlexiblePayload):
    title: str | None = None
    theme: str | None = None
    background: str | None = None
    case_detail: str | None = Field(default=None, alias="caseDetail")
    useful_expressions: str | None = Field(default=None, alias="usefulExpressions")
    applicable_question_types: list[str] | None = Field(default=None, alias="applicableQuestionTypes")
    essay_angles: str | None = Field(default=None, alias="essayAngles")
    source: str | None = None
    favorite: bool | int | None = None


class StudyPlanStatusPayload(FlexiblePayload):
    completion_status: str | None = Field(default=None, alias="completionStatus")
    tasks: list[dict[str, Any]] | None = None


class AnnouncementPayload(FlexiblePayload):
    exam_name: str | None = Field(default=None, alias="examName")
    announcement_url: str | None = Field(default=None, alias="announcementUrl")
    announcement_date: str | None = Field(default=None, alias="announcementDate")
    registration_start: str | None = Field(default=None, alias="registrationStart")
    registration_end: str | None = Field(default=None, alias="registrationEnd")
    payment_deadline: str | None = Field(default=None, alias="paymentDeadline")
    admission_ticket_date: str | None = Field(default=None, alias="admissionTicketDate")
    written_exam_date: str | None = Field(default=None, alias="writtenExamDate")
    score_release_date: str | None = Field(default=None, alias="scoreReleaseDate")
    interview_date: str | None = Field(default=None, alias="interviewDate")
    reminder_enabled: bool | int | None = Field(default=None, alias="reminderEnabled")


class StudyReviewPayload(FlexiblePayload):
    review_date: str | None = Field(default=None, alias="reviewDate")
    review_type: str | None = Field(default=None, alias="reviewType")
    completed_tasks: str | None = Field(default=None, alias="completedTasks")
    problems: str | None = None
    adjustments: str | None = None
    next_focus: str | None = Field(default=None, alias="nextFocus")
    ai_summary: str | None = Field(default=None, alias="aiSummary")


class KnowledgeItemPayload(FlexiblePayload):
    title: str | None = None
    category: str | None = None
    content: str | None = None
    tags: list[str] | None = None
    difficulty: str | None = None
    exam_frequency: str | None = Field(default=None, alias="examFrequency")
    source_type: str | None = Field(default=None, alias="sourceType")
    attachment_path: str | None = Field(default=None, alias="attachmentPath")


class PoliticsHotspotPayload(FlexiblePayload):
    title: str | None = None
    category: str | None = None
    plain_explanation: str | None = Field(default=None, alias="plainExplanation")
    policy_background: str | None = Field(default=None, alias="policyBackground")
    shenlun_angles: str | None = Field(default=None, alias="shenlunAngles")
    interview_angles: str | None = Field(default=None, alias="interviewAngles")
    essay_points: str | None = Field(default=None, alias="essayPoints")
    golden_sentences: str | None = Field(default=None, alias="goldenSentences")
    possible_exam_methods: str | None = Field(default=None, alias="possibleExamMethods")
    source: str | None = None
    published_at: str | None = Field(default=None, alias="publishedAt")


class CoachChatPayload(FlexiblePayload):
    scene: str = "学习教练"
    message: str = ""


def error_response(status_code: int, message: str, data: Any = None) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"code": status_code, "message": message, "data": data})


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    message = exc.detail if isinstance(exc.detail, str) else "请求处理失败"
    return error_response(exc.status_code, message)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    first_error = exc.errors()[0] if exc.errors() else {}
    field_path = ".".join(str(item) for item in first_error.get("loc", []) if item != "body")
    message = first_error.get("msg", "参数校验失败")
    if field_path:
        message = f"{field_path}: {message}"
    return error_response(422, message, exc.errors())


@app.on_event("startup")
def on_startup() -> None:
    init_db()


def ok(data: Any = None, message: str = "success") -> dict[str, Any]:
    return {"code": 200, "message": message, "data": data}


def page(records: list[dict[str, Any]], total: int, page_num: int, page_size: int) -> dict[str, Any]:
    return ok({"pageNum": page_num, "pageSize": page_size, "total": total, "records": records})


def limit_page(page_num: int, page_size: int) -> tuple[int, int, int]:
    page_num = max(page_num, 1)
    page_size = min(max(page_size, 1), 100)
    offset = (page_num - 1) * page_size
    return page_num, page_size, offset


def require_record(record: dict[str, Any] | None, message: str = "数据不存在") -> dict[str, Any]:
    if not record:
        raise HTTPException(status_code=404, detail=message)
    return record


def public_user(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "username": row["username"],
        "email": row["email"],
        "role": row["role"],
    }


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    current = now_text()
    expires_at = (datetime.now() + timedelta(days=14)).strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO auth_sessions (
                user_id, token_hash, expires_at, created_at, last_used_at
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, hash_token(token), expires_at, current, current),
        )
    return token


def get_current_user(authorization: str | None = Header(None)) -> dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="请先登录")
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(status_code=401, detail="请先登录")
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT u.*
            FROM auth_sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token_hash = ?
              AND s.expires_at > ?
              AND u.is_active = 1
            """,
            (hash_token(token), now_text()),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="登录已过期，请重新登录")
        conn.execute(
            "UPDATE auth_sessions SET last_used_at = ? WHERE token_hash = ?",
            (now_text(), hash_token(token)),
        )
    return dict(row)


def current_user_id(current_user: dict[str, Any]) -> int:
    return int(current_user["id"])


def require_admin(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return current_user


def normalize_question(row: dict[str, Any]) -> dict[str, Any]:
    if "options" in row:
        row["options"] = decode_json(row.get("options"), [])
    if "scoring_points" in row:
        row["scoring_points"] = decode_json(row.get("scoring_points"), [])
    return row


def normalize_professional_question(row: dict[str, Any]) -> dict[str, Any]:
    row["options"] = decode_json(row.get("options"), [])
    return row


# ============================================================================
# Interview Video Metrics - WebSocket & Scoring Functions
# ============================================================================

class InterviewWebSocketManager:
    """WebSocket connection manager for real-time interview metrics."""

    def __init__(self):
        self.active_connections: dict[int, WebSocket] = {}
        self.frame_buffers: dict[int, deque] = {}

    async def connect(self, session_id: int, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections[session_id] = websocket
        self.frame_buffers[session_id] = deque(maxlen=300)  # ~30 seconds at 10fps

    def disconnect(self, session_id: int) -> None:
        self.active_connections.pop(session_id, None)
        self.frame_buffers.pop(session_id, None)

    async def send_metrics(self, session_id: int, metrics: dict[str, Any]) -> None:
        if session_id in self.active_connections:
            await self.active_connections[session_id].send_json(metrics)

    def add_frame(self, session_id: int, frame_data: dict[str, Any]) -> None:
        if session_id in self.frame_buffers:
            self.frame_buffers[session_id].append(frame_data)

    def get_recent_frames(self, session_id: int, count: int = 10) -> list[dict[str, Any]]:
        if session_id not in self.frame_buffers:
            return []
        return list(self.frame_buffers[session_id])[-count:]


ws_manager = InterviewWebSocketManager()


def calculate_realtime_metrics(frames: list[dict[str, Any]]) -> dict[str, float]:
    """Calculate real-time non-verbal metrics from landmark frames."""
    if len(frames) < 3:
        return {"poseStability": 0.0, "eyeContact": 0.0, "expression": 0.0, "gesture": 0.0, "overall": 0.0}

    # Pose stability (shoulder height difference variance)
    shoulder_diffs = []
    for frame in frames:
        pose = frame.get("pose", [])
        if len(pose) >= 13:
            left_shoulder = pose[11]
            right_shoulder = pose[12]
            diff = abs(left_shoulder.get("y", 0) - right_shoulder.get("y", 0))
            shoulder_diffs.append(diff)

    pose_stability = 100.0
    if shoulder_diffs:
        pose_stability = max(0.0, min(100.0, 100 - np.std(shoulder_diffs) * 100))

    # Eye contact (iris center deviation from screen center)
    eye_deviations = []
    for frame in frames:
        face = frame.get("face", [])
        if len(face) >= 478:
            left_iris = face[468]
            right_iris = face[473]
            eye_center_x = (left_iris.get("x", 0.5) + right_iris.get("x", 0.5)) / 2
            eye_center_y = (left_iris.get("y", 0.5) + right_iris.get("y", 0.5)) / 2
            deviation = np.sqrt((eye_center_x - 0.5) ** 2 + (eye_center_y - 0.5) ** 2)
            eye_deviations.append(deviation)

    eye_contact = 100.0
    if eye_deviations:
        eye_contact = max(0.0, min(100.0, 100 - np.mean(eye_deviations) * 200))

    # Expression (frown + mouth pucker tension)
    tension_scores = []
    for frame in frames:
        blendshapes = frame.get("blendshapes", {})
        frown = (blendshapes.get("browDownLeft", 0) + blendshapes.get("browDownRight", 0)) / 2
        pucker = blendshapes.get("mouthPucker", 0)
        tension = frown * 0.6 + pucker * 0.4
        tension_scores.append(tension)

    expression = 100.0
    if tension_scores:
        expression = max(0.0, min(100.0, 100 - np.mean(tension_scores) * 50))

    # Gesture (wrist movement speed - moderate is best)
    wrist_speeds = []
    for i in range(1, len(frames)):
        prev_pose = frames[i - 1].get("pose", [])
        curr_pose = frames[i].get("pose", [])
        if len(prev_pose) >= 16 and len(curr_pose) >= 16:
            left_wrist_prev = prev_pose[15]
            left_wrist_curr = curr_pose[15]
            speed = np.sqrt(
                (left_wrist_curr.get("x", 0) - left_wrist_prev.get("x", 0)) ** 2 +
                (left_wrist_curr.get("y", 0) - left_wrist_prev.get("y", 0)) ** 2
            )
            wrist_speeds.append(speed)

    gesture = 100.0
    if wrist_speeds:
        avg_speed = np.mean(wrist_speeds)
        gesture = max(0.0, min(100.0, 100 - abs(avg_speed - 0.02) * 500))

    # Overall score
    overall = pose_stability * 0.20 + eye_contact * 0.25 + expression * 0.20 + gesture * 0.15 + 75 * 0.20

    return {
        "poseStability": round(pose_stability, 1),
        "eyeContact": round(eye_contact, 1),
        "expression": round(expression, 1),
        "gesture": round(gesture, 1),
        "overall": round(overall, 1)
    }


def parse_score_range(score_range: str) -> float:
    """Convert score range string like '75-80分' to numeric value."""
    match = re.search(r"\d+", score_range)
    return float(match.group()) if match else 75.0


def generate_video_feedback(metrics: dict[str, Any]) -> str:
    """Generate feedback suggestions based on video metrics."""
    feedbacks = []

    if metrics.get("poseStability", 0) < 70:
        feedbacks.append("姿态稳定性不足，建议练习保持坐姿端正，避免频繁晃动身体。")

    if metrics.get("eyeContact", 0) < 70:
        feedbacks.append("眼神偏离较多，建议练习注视摄像头，模拟与考官的眼神交流。")

    if metrics.get("expression", 0) < 70:
        feedbacks.append("表情紧张感较强，建议练习自然微笑，保持表情平和稳定。")

    if metrics.get("gesture", 0) < 70:
        feedbacks.append("手势配合不够自然，建议练习适度手势配合回答内容，增强表达感染力。")

    if not feedbacks:
        feedbacks.append("非语言表现整体良好，继续保持自然的肢体语言和眼神交流。")

    return " ".join(feedbacks)


def calculate_video_score_range(metrics: dict[str, Any]) -> str:
    """Calculate overall video score range from metrics."""
    if not metrics:
        return "未采集"

    weights = {
        "poseStability": 0.20,
        "eyeContact": 0.25,
        "expression": 0.20,
        "gesture": 0.15,
        "overall": 0.20
    }

    video_score = sum(metrics.get(key, 75) * weight for key, weight in weights.items())
    return f"{int(video_score)}-{int(video_score + 5)}分"


def calculate_speech_score_range(metrics: dict[str, Any]) -> str:
    """Calculate overall speech score range from metrics."""
    if not metrics:
        return "未采集"

    speech_score = metrics.get("speechOverall", 75)
    return f"{int(speech_score)}-{int(speech_score + 5)}分"


def generate_speech_feedback(metrics: dict[str, Any]) -> str:
    """Generate feedback suggestions based on speech metrics."""
    feedbacks = []

    volume = metrics.get("speechVolume", 0)
    if volume < 40:
        feedbacks.append("音量偏小，建议提高说话音量，确保声音清晰有力。")
    elif volume > 85:
        feedbacks.append("音量偏大，建议适当降低音量，保持平稳的语调。")

    rate = metrics.get("speechRate", 0)
    if rate > 0:
        if rate < 100:
            feedbacks.append("语速偏慢，建议适当加快语速，提升信息密度。")
        elif rate > 220:
            feedbacks.append("语速偏快，建议适当放慢节奏，让考官听清每句话。")
        else:
            feedbacks.append("语速适中，能很好地控制表达节奏。")

    pauses = metrics.get("speechPauses", 0)
    if pauses > 5:
        feedbacks.append(f"停顿次数较多（{pauses}次），建议提前梳理答题框架，减少思考性停顿。")
    elif pauses > 2:
        feedbacks.append("偶尔停顿属于正常现象，注意在关键句之间使用衔接词过渡。")

    clarity = metrics.get("speechClarity", 0)
    if clarity < 50:
        feedbacks.append("发音清晰度有待提高，建议注意吐字清晰，避免含混不清。")

    if not feedbacks:
        feedbacks.append("语音表达整体良好，声音洪亮、语速适中、表达流畅。")

    return " ".join(feedbacks)


# ============================================================================


def normalize_material(row: dict[str, Any]) -> dict[str, Any]:
    row["applicable_question_types"] = decode_json(row.get("applicable_question_types"), [])
    return row


ANNOUNCEMENT_EVENTS = [
    ("announcement_date", "公告发布"),
    ("registration_start", "报名开始"),
    ("registration_end", "报名截止"),
    ("payment_deadline", "缴费截止"),
    ("admission_ticket_date", "准考证打印"),
    ("written_exam_date", "笔试日期"),
    ("score_release_date", "成绩公布"),
    ("interview_date", "面试日期"),
]

EXPORT_TABLES = {
    "user_profiles": {"where": "", "json_columns": [], "scope": "user"},
    "positions": {"where": "WHERE deleted = 0", "json_columns": [], "scope": "user"},
    "announcements": {"where": "WHERE deleted = 0", "json_columns": [], "scope": "user"},
    "xingce_questions": {"where": "WHERE deleted = 0", "json_columns": ["options"], "scope": "public"},
    "xingce_practice_records": {"where": "", "json_columns": [], "scope": "user"},
    "xingce_error_reviews": {"where": "", "json_columns": [], "scope": "user"},
    "shenlun_questions": {"where": "WHERE deleted = 0", "json_columns": ["scoring_points"], "scope": "public"},
    "shenlun_answers": {"where": "", "json_columns": ["ai_review"], "scope": "user"},
    "materials": {"where": "WHERE deleted = 0", "json_columns": ["applicable_question_types"], "scope": "user"},
    "politics_hotspots": {"where": "WHERE deleted = 0", "json_columns": [], "scope": "public"},
    "mock_exams": {"where": "WHERE deleted = 0", "json_columns": ["module_accuracy", "module_time_usage", "error_type_distribution"], "scope": "user"},
    "interview_questions": {"where": "WHERE deleted = 0", "json_columns": [], "scope": "public"},
    "interview_practice_records": {"where": "", "json_columns": ["ai_review"], "scope": "user"},
    "professional_subject_questions": {"where": "WHERE deleted = 0", "json_columns": ["options"], "scope": "mixed"},
    "professional_practice_records": {"where": "", "json_columns": [], "scope": "user"},
    "professional_notes": {"where": "WHERE deleted = 0", "json_columns": [], "scope": "user"},
    "study_plans": {"where": "WHERE deleted = 0", "json_columns": ["tasks"], "scope": "user"},
    "study_reviews": {"where": "WHERE deleted = 0", "json_columns": [], "scope": "user"},
    "knowledge_items": {"where": "", "json_columns": ["tags"], "scope": "public"},
}


def parse_date_text(value: Any) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def normalize_string_list(value: Any, fallback: list[str]) -> list[str]:
    if isinstance(value, list):
        items = [str(item).strip() for item in value if str(item).strip()]
        return items or fallback
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return fallback


def build_announcement_reminders(rows: list[dict[str, Any]], future_days: int = 30) -> list[dict[str, Any]]:
    today = date.today()
    reminders: list[dict[str, Any]] = []
    for row in rows:
        if not row.get("reminder_enabled", 1):
            continue
        for field, event_name in ANNOUNCEMENT_EVENTS:
            event_date = parse_date_text(row.get(field))
            if event_date is None:
                continue
            days_left = (event_date - today).days
            if 0 <= days_left <= future_days:
                reminders.append(
                    {
                        "announcementId": row["id"],
                        "examName": row["exam_name"],
                        "eventName": event_name,
                        "eventDate": event_date.isoformat(),
                        "daysLeft": days_left,
                        "level": "urgent" if days_left <= 3 else "soon" if days_left <= 7 else "normal",
                        "announcementUrl": row.get("announcement_url") or "",
                    }
                )
    return sorted(reminders, key=lambda item: (item["daysLeft"], item["eventDate"], item["announcementId"]))


def decode_export_rows(rows: list[dict[str, Any]], json_columns: list[str]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        for column in json_columns:
            item[column] = decode_json(item.get(column), [] if column.endswith("s") or column == "options" else {})
        records.append(item)
    return records


def append_user_scope(where: str, scope: str, user_id: int) -> tuple[str, list[Any]]:
    params: list[Any] = []
    clause = ""
    if scope == "user":
        clause = "user_id = ?"
        params.append(user_id)
    elif scope == "mixed":
        clause = "(user_id = 0 OR user_id = ?)"
        params.append(user_id)
    if not clause:
        return where, params
    if where:
        return f"{where} AND {clause}", params
    return f"WHERE {clause}", params


@app.get("/api/v1/health")
def health() -> dict[str, Any]:
    return ok({"status": "ok", "date": today_text()})


@app.post("/api/v1/auth/register")
def register(payload: RegisterPayload) -> dict[str, Any]:
    username = payload.username.strip()
    email = payload.email.strip().lower()
    password = payload.password
    if not username or not email or len(password) < 6:
        raise HTTPException(status_code=400, detail="用户名、邮箱和至少 6 位密码不能为空")
    current = now_text()
    with get_connection() as conn:
        exists = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if exists:
            raise HTTPException(status_code=400, detail="该邮箱已注册")
        cursor = conn.execute(
            """
            INSERT INTO users (
                username, email, password_hash, role, is_active, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (username, email, hash_password(password), "user", 1, current, current),
        )
        user = conn.execute("SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone()
    seed_db(int(user["id"]))
    token = create_session(int(user["id"]))
    return ok({"token": token, "user": public_user(dict(user))})


@app.post("/api/v1/auth/login")
def login(payload: LoginPayload) -> dict[str, Any]:
    account = str(payload.account or payload.email or payload.username or "").strip()
    password = payload.password
    if not account or not password:
        raise HTTPException(status_code=400, detail="账号和密码不能为空")
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT * FROM users
            WHERE (email = ? OR username = ?)
              AND is_active = 1
            ORDER BY id
            LIMIT 1
            """,
            (account.lower(), account),
        ).fetchone()
    user = require_record(row_to_dict(row), "账号或密码错误")
    if not verify_password(password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="账号或密码错误")
    token = create_session(int(user["id"]))
    return ok({"token": token, "user": public_user(user)})


@app.get("/api/v1/auth/me")
def auth_me(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return ok(public_user(current_user))


@app.post("/api/v1/auth/logout")
def logout(
    authorization: str | None = Header(None),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    token = authorization.removeprefix("Bearer ").strip() if authorization else ""
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM auth_sessions WHERE user_id = ? AND token_hash = ?",
            (current_user_id(current_user), hash_token(token)),
        )
    return ok(True)


@app.get("/api/v1/admin/users")
def list_users(current_user: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, username, email, role, is_active, created_at, updated_at
            FROM users
            ORDER BY id
            """
        ).fetchall()
    return ok({"records": rows_to_dicts(rows), "currentAdmin": public_user(current_user)})


@app.get("/api/v1/user/profile")
def get_profile(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM user_profiles WHERE user_id = ? ORDER BY id LIMIT 1", (user_id,)).fetchone()
    return ok(require_record(row_to_dict(row), "请先创建备考档案"))


@app.put("/api/v1/user/profile")
def save_profile(
    payload: ProfilePayload,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    data = payload.to_payload()
    required = [
        "target_exam",
        "target_region",
        "target_position_direction",
        "current_stage",
        "daily_study_minutes",
        "current_xingce_level",
        "current_shenlun_level",
    ]
    if any(not data.get(field) for field in required):
        raise HTTPException(status_code=400, detail="备考档案字段不完整")

    current = now_text()
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        existing = conn.execute("SELECT id FROM user_profiles WHERE user_id = ? ORDER BY id LIMIT 1", (user_id,)).fetchone()
        values = (
            data["target_exam"],
            data["target_region"],
            data["target_position_direction"],
            data["current_stage"],
            int(data["daily_study_minutes"]),
            data["current_xingce_level"],
            data["current_shenlun_level"],
            1 if data.get("need_professional_subject") else 0,
            1 if data.get("entered_interview") else 0,
            current,
        )
        if existing:
            conn.execute(
                """
                UPDATE user_profiles
                SET target_exam = ?, target_region = ?, target_position_direction = ?,
                    current_stage = ?, daily_study_minutes = ?, current_xingce_level = ?,
                    current_shenlun_level = ?, need_professional_subject = ?,
                    entered_interview = ?, updated_at = ?
                WHERE id = ?
                """,
                (*values, existing["id"]),
            )
        else:
            conn.execute(
                """
                INSERT INTO user_profiles (
                    user_id, target_exam, target_region, target_position_direction, current_stage,
                    daily_study_minutes, current_xingce_level, current_shenlun_level,
                    need_professional_subject, entered_interview, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, *values[:-1], current, current),
            )
    return get_profile(current_user)


@app.get("/api/v1/user/ability-profile")
def ability_profile(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        records = rows_to_dicts(
            conn.execute(
                """
                SELECT module, sub_module, COUNT(*) AS total,
                       SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) AS correct
                FROM xingce_practice_records
                WHERE user_id = ?
                GROUP BY module, sub_module
                """,
                (user_id,),
            ).fetchall()
        )
        errors = rows_to_dicts(
            conn.execute(
                """
                SELECT error_reason, COUNT(*) AS count
                FROM xingce_error_reviews
                WHERE user_id = ?
                GROUP BY error_reason
                ORDER BY count DESC
                """,
                (user_id,),
            ).fetchall()
        )
    weak_modules = [
        f"{item.get('sub_module') or item.get('module')}正确率偏低"
        for item in records
        if item["total"] and (item["correct"] or 0) / item["total"] < 0.75
    ]
    if not weak_modules:
        weak_modules = ["图形推理稳定性", "申论要点完整度", "错题复盘连续性"]
    return ok(
        {
            "xingceWeakModules": weak_modules,
            "shenlunWeakTypes": ["归纳概括题", "综合分析题"],
            "politicsMaterialStatus": "已建立素材库，建议每日新增 1 条",
            "interviewExpressionLevel": "待训练",
            "mockStability": "样本不足，建议每周至少 1 次模考",
            "commonErrorTags": errors,
            "prioritySuggestions": "优先稳定图推识别顺序，并把申论答案固定为“要点+解释+对策”的结构。",
        }
    )


@app.get("/api/v1/positions")
def list_positions(
    pageNum: int = Query(1),
    pageSize: int = Query(10),
    examName: str | None = Query(None),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    page_num, page_size, offset = limit_page(pageNum, pageSize)
    user_id = current_user_id(current_user)
    params: list[Any] = [user_id]
    where = "WHERE deleted = 0 AND user_id = ?"
    if examName:
        where += " AND exam_name LIKE ?"
        params.append(f"%{examName}%")
    with get_connection() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM positions {where}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM positions {where} ORDER BY id DESC LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()
    return page(rows_to_dicts(rows), total, page_num, page_size)


@app.post("/api/v1/positions")
def create_position(
    payload: PositionPayload,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    data = payload.to_payload()
    required = ["exam_name", "recruit_unit", "position_name", "recruit_count"]
    if any(not data.get(field) for field in required):
        raise HTTPException(status_code=400, detail="岗位核心字段不完整")
    current = now_text()
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO positions (
                user_id, exam_name, recruit_unit, position_name, recruit_count,
                education_requirement, major_requirement, political_requirement,
                grassroots_requirement, fresh_graduate_only, need_professional_subject,
                previous_interview_score, previous_competition_ratio, match_result,
                match_reason, announcement_date, registration_end, written_exam_date,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                data["exam_name"],
                data["recruit_unit"],
                data["position_name"],
                int(data.get("recruit_count", 1)),
                data.get("education_requirement", "未填写"),
                data.get("major_requirement", "未填写"),
                data.get("political_requirement", "不限"),
                data.get("grassroots_requirement", "不限"),
                1 if data.get("fresh_graduate_only") else 0,
                1 if data.get("need_professional_subject") else 0,
                data.get("previous_interview_score"),
                data.get("previous_competition_ratio"),
                data.get("match_result"),
                data.get("match_reason"),
                data.get("announcement_date"),
                data.get("registration_end"),
                data.get("written_exam_date"),
                current,
                current,
            ),
        )
        row = conn.execute("SELECT * FROM positions WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return ok(row_to_dict(row))


@app.put("/api/v1/positions/{position_id}")
def update_position(
    position_id: int,
    payload: PositionPayload,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    data = payload.to_payload()
    allowed = [
        "exam_name",
        "recruit_unit",
        "position_name",
        "recruit_count",
        "education_requirement",
        "major_requirement",
        "political_requirement",
        "grassroots_requirement",
        "previous_interview_score",
        "previous_competition_ratio",
        "match_result",
        "match_reason",
        "announcement_date",
        "registration_end",
        "written_exam_date",
    ]
    fields = [field for field in allowed if field in data]
    if not fields:
        raise HTTPException(status_code=400, detail="没有可更新字段")
    values = [data[field] for field in fields]
    set_sql = ", ".join([f"{field} = ?" for field in fields])
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        conn.execute(
            f"UPDATE positions SET {set_sql}, updated_at = ? WHERE id = ? AND user_id = ? AND deleted = 0",
            [*values, now_text(), position_id, user_id],
        )
        row = conn.execute(
            "SELECT * FROM positions WHERE id = ? AND user_id = ? AND deleted = 0",
            (position_id, user_id),
        ).fetchone()
    return ok(require_record(row_to_dict(row)))


@app.delete("/api/v1/positions/{position_id}")
def delete_position(
    position_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        cursor = conn.execute(
            "UPDATE positions SET deleted = 1, updated_at = ? WHERE id = ? AND user_id = ?",
            (now_text(), position_id, user_id),
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="岗位不存在")
    return ok(True)


@app.post("/api/v1/positions/{position_id}/analyze")
def analyze_position(
    position_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM positions WHERE id = ? AND user_id = ? AND deleted = 0",
            (position_id, user_id),
        ).fetchone()
        position = require_record(row_to_dict(row))
        ratio = position.get("previous_competition_ratio") or ""
        score = position.get("previous_interview_score") or 0
        if "150" in ratio or score >= 75:
            result = "冲"
            reason = "竞争强度偏高，建议作为冲刺岗位，同时准备稳妥岗位。"
        elif "不限" in position.get("major_requirement", ""):
            result = "稳"
            reason = "条件匹配度较高，但不限专业可能提高竞争，需要持续跟踪报名人数。"
        else:
            result = "保底"
            reason = "限制条件相对明确，若个人条件符合，可作为保底岗位重点关注。"
        conn.execute(
            "UPDATE positions SET match_result = ?, match_reason = ?, updated_at = ? WHERE id = ? AND user_id = ?",
            (result, reason, now_text(), position_id, user_id),
        )
    return ok({"matchResult": result, "matchReason": reason})


@app.get("/api/v1/announcements")
def list_announcements(
    pageNum: int = 1,
    pageSize: int = 10,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    page_num, page_size, offset = limit_page(pageNum, pageSize)
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM announcements WHERE deleted = 0 AND user_id = ?",
            (user_id,),
        ).fetchone()[0]
        rows = conn.execute(
            "SELECT * FROM announcements WHERE deleted = 0 AND user_id = ? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user_id, page_size, offset),
        ).fetchall()
    return page(rows_to_dicts(rows), total, page_num, page_size)


@app.get("/api/v1/announcements/reminders")
def list_announcement_reminders(
    futureDays: int = Query(30, ge=1, le=180),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM announcements
            WHERE deleted = 0 AND reminder_enabled = 1 AND user_id = ?
            ORDER BY id DESC
            """,
            (user_id,),
        ).fetchall()
    reminders = build_announcement_reminders(rows_to_dicts(rows), futureDays)
    return ok({"today": today_text(), "futureDays": futureDays, "records": reminders})


@app.post("/api/v1/announcements")
def create_announcement(
    payload: dict[str, Any] = Body(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    if not payload.get("exam_name"):
        raise HTTPException(status_code=400, detail="考试名称不能为空")
    current = now_text()
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO announcements (
                user_id, exam_name, announcement_url, announcement_date, registration_start,
                registration_end, payment_deadline, admission_ticket_date,
                written_exam_date, score_release_date, interview_date,
                reminder_enabled, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                payload["exam_name"],
                payload.get("announcement_url"),
                payload.get("announcement_date"),
                payload.get("registration_start"),
                payload.get("registration_end"),
                payload.get("payment_deadline"),
                payload.get("admission_ticket_date"),
                payload.get("written_exam_date"),
                payload.get("score_release_date"),
                payload.get("interview_date"),
                1 if payload.get("reminder_enabled", True) else 0,
                current,
                current,
            ),
        )
        row = conn.execute("SELECT * FROM announcements WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return ok(row_to_dict(row))


@app.put("/api/v1/announcements/{announcement_id}")
def update_announcement(
    announcement_id: int,
    payload: AnnouncementPayload,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    data = payload.to_payload()
    allowed = [
        "exam_name",
        "announcement_url",
        "announcement_date",
        "registration_start",
        "registration_end",
        "payment_deadline",
        "admission_ticket_date",
        "written_exam_date",
        "score_release_date",
        "interview_date",
        "reminder_enabled",
    ]
    fields = [field for field in allowed if field in data]
    if not fields:
        raise HTTPException(status_code=400, detail="没有可更新字段")
    values = [data[field] for field in fields]
    set_sql = ", ".join([f"{field} = ?" for field in fields])
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        conn.execute(
            f"UPDATE announcements SET {set_sql}, updated_at = ? WHERE id = ? AND user_id = ? AND deleted = 0",
            [*values, now_text(), announcement_id, user_id],
        )
        row = conn.execute(
            "SELECT * FROM announcements WHERE id = ? AND user_id = ? AND deleted = 0",
            (announcement_id, user_id),
        ).fetchone()
    return ok(require_record(row_to_dict(row)))


@app.delete("/api/v1/announcements/{announcement_id}")
def delete_announcement(
    announcement_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        cursor = conn.execute(
            "UPDATE announcements SET deleted = 1, updated_at = ? WHERE id = ? AND user_id = ?",
            (now_text(), announcement_id, user_id),
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="公告不存在")
    return ok(True)


@app.get("/api/v1/xingce/questions")
def list_xingce_questions(
    module: str | None = None,
    subModule: str | None = None,
    pageNum: int = 1,
    pageSize: int = 10,
) -> dict[str, Any]:
    page_num, page_size, offset = limit_page(pageNum, pageSize)
    params: list[Any] = []
    where = "WHERE deleted = 0"
    if module:
        where += " AND module = ?"
        params.append(module)
    if subModule:
        where += " AND sub_module = ?"
        params.append(subModule)
    with get_connection() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM xingce_questions {where}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM xingce_questions {where} ORDER BY id LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()
    return page([normalize_question(dict(row)) for row in rows], total, page_num, page_size)


@app.post("/api/v1/xingce/practice-records")
def create_xingce_record(
    payload: dict[str, Any] = Body(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    question_id = int(payload.get("question_id") or payload.get("questionId") or 0)
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        question = conn.execute("SELECT * FROM xingce_questions WHERE id = ?", (question_id,)).fetchone()
        question_dict = require_record(row_to_dict(question), "题目不存在")
        user_answer = payload.get("user_answer") or payload.get("userAnswer")
        is_correct = 1 if user_answer == question_dict["answer"] else 0
        current = now_text()
        cursor = conn.execute(
            """
            INSERT INTO xingce_practice_records (
                user_id, question_id, user_answer, is_correct, time_spent_seconds,
                practice_mode, module, sub_module, practiced_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                question_id,
                user_answer,
                is_correct,
                int(payload.get("time_spent_seconds") or payload.get("timeSpentSeconds") or 0),
                payload.get("practice_mode") or payload.get("practiceMode") or "专项",
                question_dict["module"],
                question_dict["sub_module"],
                current,
                current,
                current,
            ),
        )
    return ok(
        {
            "id": cursor.lastrowid,
            "isCorrect": bool(is_correct),
            "answer": question_dict["answer"],
            "explanation": question_dict["explanation"],
        }
    )


@app.get("/api/v1/xingce/practice-records")
def list_xingce_records(
    pageNum: int = 1,
    pageSize: int = 20,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    page_num, page_size, offset = limit_page(pageNum, pageSize)
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM xingce_practice_records WHERE user_id = ?",
            (user_id,),
        ).fetchone()[0]
        rows = conn.execute(
            "SELECT * FROM xingce_practice_records WHERE user_id = ? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user_id, page_size, offset),
        ).fetchall()
    return page(rows_to_dicts(rows), total, page_num, page_size)


@app.post("/api/v1/xingce/error-reviews")
def create_error_review(
    payload: dict[str, Any] = Body(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    current = now_text()
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO xingce_error_reviews (
                user_id, question_id, error_reason, error_detail, ai_explanation,
                review_status, next_review_date, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                int(payload.get("question_id") or payload.get("questionId")),
                payload.get("error_reason") or payload.get("errorReason"),
                payload.get("error_detail") or payload.get("errorDetail"),
                payload.get("ai_explanation") or payload.get("aiExplanation"),
                payload.get("review_status") or payload.get("reviewStatus") or "待复盘",
                payload.get("next_review_date") or payload.get("nextReviewDate"),
                current,
                current,
            ),
        )
        row = conn.execute("SELECT * FROM xingce_error_reviews WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return ok(row_to_dict(row))


@app.get("/api/v1/xingce/error-reviews")
def list_error_reviews(
    reviewStatus: str | None = None,
    pageNum: int = 1,
    pageSize: int = 20,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    page_num, page_size, offset = limit_page(pageNum, pageSize)
    user_id = current_user_id(current_user)
    params: list[Any] = [user_id]
    where = "WHERE user_id = ?"
    if reviewStatus:
        where += " AND review_status = ?"
        params.append(reviewStatus)
    with get_connection() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM xingce_error_reviews {where}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM xingce_error_reviews {where} ORDER BY id DESC LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()
    return page(rows_to_dicts(rows), total, page_num, page_size)


@app.post("/api/v1/xingce/questions/{question_id}/ai-explain")
async def ai_explain_xingce(
    question_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    with get_connection() as conn:
        question = conn.execute("SELECT * FROM xingce_questions WHERE id = ?", (question_id,)).fetchone()
    question_dict = require_record(row_to_dict(question), "题目不存在")
    reply = await call_deepseek(
        "行测讲题",
        f"请讲解这道{question_dict['sub_module']}题：{question_dict['stem']}",
        user_id=current_user_id(current_user),
    )
    return ok({"explanation": reply, "errorReasonSuggestion": "规律方向判断不稳"})


@app.get("/api/v1/shenlun/questions")
def list_shenlun_questions(questionType: str | None = None, pageNum: int = 1, pageSize: int = 10) -> dict[str, Any]:
    page_num, page_size, offset = limit_page(pageNum, pageSize)
    params: list[Any] = []
    where = "WHERE deleted = 0"
    if questionType:
        where += " AND question_type = ?"
        params.append(questionType)
    with get_connection() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM shenlun_questions {where}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM shenlun_questions {where} ORDER BY id LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()
    return page([normalize_question(dict(row)) for row in rows], total, page_num, page_size)


@app.post("/api/v1/shenlun/answers")
def create_shenlun_answer(
    payload: dict[str, Any] = Body(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    answer = payload.get("answer_content") or payload.get("answerContent")
    if not answer:
        raise HTTPException(status_code=400, detail="申论答案不能为空")
    current = now_text()
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO shenlun_answers (
                user_id, question_id, answer_content, word_count, submitted_at,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                int(payload.get("question_id") or payload.get("questionId") or 1),
                answer,
                len(answer),
                current,
                current,
                current,
            ),
        )
        row = conn.execute("SELECT * FROM shenlun_answers WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return ok(row_to_dict(row))


@app.get("/api/v1/shenlun/answers")
def list_shenlun_answers(
    pageNum: int = 1,
    pageSize: int = 20,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    page_num, page_size, offset = limit_page(pageNum, pageSize)
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        total = conn.execute("SELECT COUNT(*) FROM shenlun_answers WHERE user_id = ?", (user_id,)).fetchone()[0]
        rows = conn.execute(
            "SELECT * FROM shenlun_answers WHERE user_id = ? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user_id, page_size, offset),
        ).fetchall()
    return page(rows_to_dicts(rows), total, page_num, page_size)


@app.post("/api/v1/shenlun/answers/{answer_id}/ai-review")
async def review_shenlun_answer(
    answer_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        answer = conn.execute(
            "SELECT * FROM shenlun_answers WHERE id = ? AND user_id = ?",
            (answer_id, user_id),
        ).fetchone()
    answer_dict = require_record(row_to_dict(answer), "申论答案不存在")
    review = await call_deepseek_json(
        "申论批改",
        (
            "请批改这份申论答案，并返回字段：scoreRange、mainProblem、missingPoints、"
            f"logicAdvice、optimizedAnswer。答案内容：{answer_dict['answer_content']}"
        ),
        build_review_payload(""),
        user_id=user_id,
    )
    review = build_review_payload(review)
    with get_connection() as conn:
        conn.execute(
            "UPDATE shenlun_answers SET ai_review = ?, score_range = ?, updated_at = ? WHERE id = ? AND user_id = ?",
            (encode_json(review), review["scoreRange"], now_text(), answer_id, user_id),
        )
    return ok(review)


@app.get("/api/v1/materials")
def list_materials(
    theme: str | None = None,
    pageNum: int = 1,
    pageSize: int = 20,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    page_num, page_size, offset = limit_page(pageNum, pageSize)
    user_id = current_user_id(current_user)
    params: list[Any] = [user_id]
    where = "WHERE deleted = 0 AND user_id = ?"
    if theme:
        where += " AND theme = ?"
        params.append(theme)
    with get_connection() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM materials {where}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM materials {where} ORDER BY favorite DESC, id DESC LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()
    records = [normalize_material(item) for item in rows_to_dicts(rows)]
    return page(records, total, page_num, page_size)


@app.post("/api/v1/materials")
def create_material(
    payload: MaterialPayload,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    data = payload.to_payload()
    if not data.get("title") or not data.get("theme"):
        raise HTTPException(status_code=400, detail="素材标题和主题不能为空")
    current = now_text()
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO materials (
                user_id, title, theme, background, case_detail, useful_expressions,
                applicable_question_types, essay_angles, source, favorite,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                data["title"],
                data["theme"],
                data.get("background"),
                data.get("case_detail"),
                data.get("useful_expressions"),
                encode_json(data.get("applicable_question_types") or []),
                data.get("essay_angles"),
                data.get("source", "个人整理"),
                1 if data.get("favorite") else 0,
                current,
                current,
            ),
        )
        row = conn.execute("SELECT * FROM materials WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return ok(normalize_material(row_to_dict(row)))


@app.put("/api/v1/materials/{material_id}")
def update_material(
    material_id: int,
    payload: MaterialPayload,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    data = payload.to_payload()
    allowed = [
        "title",
        "theme",
        "background",
        "case_detail",
        "useful_expressions",
        "applicable_question_types",
        "essay_angles",
        "source",
        "favorite",
    ]
    fields = [field for field in allowed if field in data]
    if not fields:
        raise HTTPException(status_code=400, detail="没有可更新字段")
    values = [encode_json(data[field]) if field == "applicable_question_types" else data[field] for field in fields]
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        conn.execute(
            f"UPDATE materials SET {', '.join([f'{field} = ?' for field in fields])}, updated_at = ? WHERE id = ? AND user_id = ? AND deleted = 0",
            [*values, now_text(), material_id, user_id],
        )
        row = conn.execute(
            "SELECT * FROM materials WHERE id = ? AND user_id = ? AND deleted = 0",
            (material_id, user_id),
        ).fetchone()
    return ok(normalize_material(require_record(row_to_dict(row))))


@app.delete("/api/v1/materials/{material_id}")
def delete_material(
    material_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        cursor = conn.execute(
            "UPDATE materials SET deleted = 1, updated_at = ? WHERE id = ? AND user_id = ?",
            (now_text(), material_id, user_id),
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="素材不存在")
    return ok(True)


@app.patch("/api/v1/materials/{material_id}/favorite")
def toggle_material_favorite(
    material_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        row = conn.execute(
            "SELECT favorite FROM materials WHERE id = ? AND user_id = ? AND deleted = 0",
            (material_id, user_id),
        ).fetchone()
        current = require_record(row_to_dict(row))
        next_value = 0 if current["favorite"] else 1
        conn.execute(
            "UPDATE materials SET favorite = ?, updated_at = ? WHERE id = ? AND user_id = ?",
            (next_value, now_text(), material_id, user_id),
        )
    return ok({"favorite": bool(next_value)})


@app.get("/api/v1/politics-hotspots")
def list_hotspots(
    category: str | None = None,
    pageNum: int = 1,
    pageSize: int = 20,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    page_num, page_size, offset = limit_page(pageNum, pageSize)
    params: list[Any] = []
    where = "WHERE deleted = 0"
    if category:
        where += " AND category = ?"
        params.append(category)
    with get_connection() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM politics_hotspots {where}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM politics_hotspots {where} ORDER BY id DESC LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()
    return page(rows_to_dicts(rows), total, page_num, page_size)


@app.post("/api/v1/politics-hotspots/ai-interpret")
async def interpret_hotspot(
    payload: dict[str, Any] = Body(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    title = payload.get("title", "时政热点")
    source_text = payload.get("sourceText") or payload.get("source_text") or ""
    result = await call_deepseek_json(
        "时政热点解读",
        (
            f"请解读热点《{title}》，材料：{source_text}。"
            "返回字段：plainExplanation、shenlunAngles、interviewAngles、goldenSentences。"
        ),
        {
            "plainExplanation": "建议从政策背景、基层治理、群众获得感和青年干部担当四个角度积累。",
            "shenlunAngles": ["政策背景", "治理能力", "群众获得感"],
            "interviewAngles": ["怎么看", "怎么办", "青年干部如何做"],
            "goldenSentences": ["把政策温度转化为民生质感。"],
        },
        user_id=current_user_id(current_user),
    )
    return ok(
        {
            "title": title,
            "plainExplanation": str(result.get("plainExplanation") or result.get("rawText") or ""),
            "shenlunAngles": normalize_string_list(result.get("shenlunAngles"), ["政策背景", "治理能力", "群众获得感"]),
            "interviewAngles": normalize_string_list(result.get("interviewAngles"), ["怎么看", "怎么办", "青年干部如何做"]),
            "goldenSentences": normalize_string_list(result.get("goldenSentences"), ["把政策温度转化为民生质感。"]),
        }
    )


@app.post("/api/v1/politics-hotspots")
def create_politics_hotspot(
    payload: PoliticsHotspotPayload,
    current_user: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    """创建时政热点（管理员权限）。"""
    data = payload.to_payload()
    if not data.get("title"):
        raise HTTPException(status_code=400, detail="标题不能为空")
    current = now_text()
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO politics_hotspots (
                title, category, plain_explanation, policy_background,
                shenlun_angles, interview_angles, essay_points, golden_sentences,
                possible_exam_methods, source, published_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["title"],
                data.get("category"),
                data.get("plain_explanation"),
                data.get("policy_background"),
                data.get("shenlun_angles"),
                data.get("interview_angles"),
                data.get("essay_points"),
                data.get("golden_sentences"),
                data.get("possible_exam_methods"),
                data.get("source"),
                data.get("published_at") or today_text(),
                current,
                current,
            ),
        )
        row = conn.execute("SELECT * FROM politics_hotspots WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return ok(row_to_dict(row))


@app.put("/api/v1/politics-hotspots/{hotspot_id}")
def update_politics_hotspot(
    hotspot_id: int,
    payload: PoliticsHotspotPayload,
    current_user: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    """更新时政热点（管理员权限）。"""
    data = payload.to_payload()
    allowed = [
        "title",
        "category",
        "plain_explanation",
        "policy_background",
        "shenlun_angles",
        "interview_angles",
        "essay_points",
        "golden_sentences",
        "possible_exam_methods",
        "source",
        "published_at",
    ]
    fields = [field for field in allowed if field in data]
    if not fields:
        raise HTTPException(status_code=400, detail="没有可更新字段")
    values = [data[field] for field in fields]
    set_sql = ", ".join([f"{field} = ?" for field in fields])
    with get_connection() as conn:
        conn.execute(
            f"UPDATE politics_hotspots SET {set_sql}, updated_at = ? WHERE id = ? AND deleted = 0",
            [*values, now_text(), hotspot_id],
        )
        row = conn.execute(
            "SELECT * FROM politics_hotspots WHERE id = ? AND deleted = 0",
            (hotspot_id,),
        ).fetchone()
    return ok(require_record(row_to_dict(row), "热点不存在"))


@app.delete("/api/v1/politics-hotspots/{hotspot_id}")
def delete_politics_hotspot(
    hotspot_id: int,
    current_user: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    """删除时政热点（管理员权限）。"""
    with get_connection() as conn:
        cursor = conn.execute(
            "UPDATE politics_hotspots SET deleted = 1, updated_at = ? WHERE id = ?",
            (now_text(), hotspot_id),
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="热点不存在")
    return ok(True)


@app.get("/api/v1/mock-exams")
def list_mock_exams(
    pageNum: int = 1,
    pageSize: int = 20,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    page_num, page_size, offset = limit_page(pageNum, pageSize)
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM mock_exams WHERE deleted = 0 AND user_id = ?",
            (user_id,),
        ).fetchone()[0]
        rows = conn.execute(
            "SELECT * FROM mock_exams WHERE deleted = 0 AND user_id = ? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user_id, page_size, offset),
        ).fetchall()
    records = rows_to_dicts(rows)
    for item in records:
        item["module_accuracy"] = decode_json(item.get("module_accuracy"), {})
        item["module_time_usage"] = decode_json(item.get("module_time_usage"), {})
        item["error_type_distribution"] = decode_json(item.get("error_type_distribution"), {})
    return page(records, total, page_num, page_size)


@app.post("/api/v1/mock-exams")
def create_mock_exam(
    payload: dict[str, Any] = Body(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    current = now_text()
    user_id = current_user_id(current_user)
    xingce_score = float(payload.get("xingce_estimated_score") or payload.get("xingceEstimatedScore") or 0)
    shenlun_mid = float(payload.get("shenlun_mid_score") or payload.get("shenlunMidScore") or 65)
    total_score = xingce_score + shenlun_mid
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO mock_exams (
                user_id, exam_type, exam_name, xingce_estimated_score, shenlun_score_range,
                total_estimated_score, module_accuracy, module_time_usage,
                error_type_distribution, next_suggestion, started_at, finished_at,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                payload.get("exam_type") or payload.get("examType") or "行测+申论",
                payload.get("exam_name") or payload.get("examName") or f"{today_text()} 模考",
                xingce_score,
                payload.get("shenlun_score_range") or payload.get("shenlunScoreRange") or "60-70分",
                total_score,
                encode_json(payload.get("module_accuracy") or {"图推": 0.68, "资料分析": 0.82, "言语": 0.76}),
                encode_json(payload.get("module_time_usage") or {"行测": 7200, "申论": 9000}),
                encode_json(payload.get("error_type_distribution") or {"规律判断错": 5, "时间不足": 3}),
                "下次模考优先控制图推耗时，并把资料分析稳定在 80% 以上。",
                payload.get("started_at") or current,
                payload.get("finished_at") or current,
                current,
                current,
            ),
        )
        row = conn.execute("SELECT * FROM mock_exams WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return ok(row_to_dict(row))


@app.get("/api/v1/mock-exams/{mock_id}/report")
def get_mock_report(
    mock_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM mock_exams WHERE id = ? AND user_id = ? AND deleted = 0",
            (mock_id, user_id),
        ).fetchone()
    item = require_record(row_to_dict(row), "模考不存在")
    return ok(
        {
            "moduleAccuracy": decode_json(item.get("module_accuracy"), {}),
            "moduleTimeUsage": decode_json(item.get("module_time_usage"), {}),
            "errorTypeDistribution": decode_json(item.get("error_type_distribution"), {}),
            "nextSuggestion": item.get("next_suggestion"),
        }
    )


@app.post("/api/v1/mock-exams/{mock_id}/ai-review")
async def ai_review_mock(
    mock_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    report = get_mock_report(mock_id, current_user)["data"]
    result = await call_deepseek_json(
        "模考复盘",
        f"请根据模考报告给出复盘建议，返回字段：review、weakModules、nextActions。报告：{report}",
        {
            "review": "本次模考建议先复盘错题类型，再把时间分配问题拆到下一次限时训练里。",
            "weakModules": ["图推", "申论要点"],
            "nextActions": ["复盘错题", "补一组资料分析", "整理申论素材"],
        },
        user_id=user_id,
    )
    return ok(
        {
            "review": str(result.get("review") or result.get("rawText") or ""),
            "weakModules": normalize_string_list(result.get("weakModules"), ["图推", "申论要点"]),
            "nextActions": normalize_string_list(result.get("nextActions"), ["复盘错题", "补一组资料分析", "整理申论素材"]),
        }
    )


# ============================================================================
# Interview WebSocket Endpoint
# ============================================================================

@app.websocket("/ws/interview/{session_id}")
async def interview_websocket(websocket: WebSocket, session_id: int):
    """WebSocket endpoint for real-time interview video metrics."""
    await ws_manager.connect(session_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()

            # Store frame data
            ws_manager.add_frame(session_id, data)

            # Calculate real-time metrics (last 10 frames)
            recent_frames = ws_manager.get_recent_frames(session_id, 10)
            metrics = calculate_realtime_metrics(recent_frames)

            # Send metrics back to client
            await ws_manager.send_metrics(session_id, {
                "type": "metrics_update",
                "metrics": metrics
            })
    except WebSocketDisconnect:
        ws_manager.disconnect(session_id)


@app.get("/api/v1/interview/questions")
def list_interview_questions(
    questionType: str | None = None,
    pageNum: int = 1,
    pageSize: int = 10,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    page_num, page_size, offset = limit_page(pageNum, pageSize)
    params: list[Any] = []
    where = "WHERE deleted = 0"
    if questionType:
        where += " AND question_type = ?"
        params.append(questionType)
    with get_connection() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM interview_questions {where}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM interview_questions {where} ORDER BY id LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()
    return page(rows_to_dicts(rows), total, page_num, page_size)


@app.post("/api/v1/interview/practice-records")
def create_interview_record(
    payload: dict[str, Any] = Body(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    answer = payload.get("answer_text") or payload.get("answerText")
    if not answer:
        raise HTTPException(status_code=400, detail="面试作答不能为空")
    current = now_text()
    user_id = current_user_id(current_user)

    # Handle video metrics data
    video_metrics = payload.get("video_metrics") or payload.get("videoMetrics")
    video_score_range = None
    has_video = 0
    if video_metrics:
        video_score_range = calculate_video_score_range(video_metrics)
        has_video = 1

    # Handle speech metrics data
    speech_metrics = payload.get("speech_metrics") or payload.get("speechMetrics")
    speech_score_range = None
    has_speech = 0
    if speech_metrics:
        speech_score_range = calculate_speech_score_range(speech_metrics)
        has_speech = 1

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO interview_practice_records (
                user_id, question_id, answer_text, duration_seconds,
                video_metrics, video_score_range, has_video,
                speech_metrics, speech_score_range, has_speech,
                practiced_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                int(payload.get("question_id") or payload.get("questionId") or 1),
                answer,
                int(payload.get("duration_seconds") or payload.get("durationSeconds") or 180),
                encode_json(video_metrics) if video_metrics else None,
                video_score_range,
                has_video,
                encode_json(speech_metrics) if speech_metrics else None,
                speech_score_range,
                has_speech,
                current,
                current,
                current,
            ),
        )
        row = conn.execute("SELECT * FROM interview_practice_records WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return ok(row_to_dict(row))


@app.get("/api/v1/interview/practice-records")
def list_interview_records(
    pageNum: int = 1,
    pageSize: int = 20,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    page_num, page_size, offset = limit_page(pageNum, pageSize)
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM interview_practice_records WHERE user_id = ?",
            (user_id,),
        ).fetchone()[0]
        rows = conn.execute(
            """
            SELECT r.*, q.title AS question_title, q.question_type
            FROM interview_practice_records r
            LEFT JOIN interview_questions q ON q.id = r.question_id
            WHERE r.user_id = ?
            ORDER BY r.id DESC
            LIMIT ? OFFSET ?
            """,
            (user_id, page_size, offset),
        ).fetchall()
    records = rows_to_dicts(rows)
    for item in records:
        item["ai_review"] = decode_json(item.get("ai_review"), {})
    return page(records, total, page_num, page_size)


@app.post("/api/v1/interview/practice-records/{record_id}/ai-review")
async def review_interview(
    record_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM interview_practice_records WHERE id = ? AND user_id = ?",
            (record_id, user_id),
        ).fetchone()
    item = require_record(row_to_dict(row), "面试记录不存在")

    # Text scoring via DeepSeek
    review_result = await call_deepseek_json(
        "面试评分",
        (
            "请评价这份面试作答，返回字段：scoreRange、mainProblem、improvementAdvice、optimizedAnswer。"
            f"作答内容：{item['answer_text']}"
        ),
        {
            "scoreRange": "75-80分",
            "mainProblem": "结构较清楚，但部分措施还不够具体。",
            "improvementAdvice": "建议补充群众视角、责任分工和跟踪反馈机制。",
            "optimizedAnswer": "",
        },
        user_id=user_id,
    )

    text_score_range = str(review_result.get("scoreRange") or "75-80分")
    text_score = parse_score_range(text_score_range)

    # Video scoring
    video_metrics = decode_json(item.get("video_metrics"), {})
    video_score_range = item.get("video_score_range")
    video_feedback = None

    # Speech scoring
    speech_metrics = decode_json(item.get("speech_metrics"), {})
    speech_score_range = item.get("speech_score_range")
    speech_feedback = None

    coach_advice = None
    final_score_range = text_score_range

    # Fusion scoring: text(40%) + speech(40%) + video(20%)
    has_video = bool(video_metrics and video_score_range and video_score_range != "未采集")
    has_speech = bool(speech_metrics and speech_score_range and speech_score_range != "未采集")

    if has_video and has_speech:
        video_score = parse_score_range(video_score_range)
        speech_score = parse_score_range(speech_score_range)
        final_score = text_score * 0.40 + speech_score * 0.40 + video_score * 0.20
        final_score_range = f"{int(final_score)}-{int(final_score + 5)}分"
        video_feedback = generate_video_feedback(video_metrics)
        speech_feedback = generate_speech_feedback(speech_metrics)
    elif has_video:
        video_score = parse_score_range(video_score_range)
        final_score = text_score * 0.60 + video_score * 0.40
        final_score_range = f"{int(final_score)}-{int(final_score + 5)}分"
        video_feedback = generate_video_feedback(video_metrics)
    elif has_speech:
        speech_score = parse_score_range(speech_score_range)
        final_score = text_score * 0.60 + speech_score * 0.40
        final_score_range = f"{int(final_score)}-{int(final_score + 5)}分"
        speech_feedback = generate_speech_feedback(speech_metrics)

    # Generate AI coach advice when speech or video available
    if has_video:
        try:
            coach_advice = await generate_interview_coach_advice(
                video_metrics, text_score, video_score if has_video else text_score, user_id=user_id
            )
        except Exception:
            coach_advice = None

    review = {
        "scoreRange": text_score_range,
        "textScoreRange": text_score_range,
        "videoScoreRange": video_score_range or "未采集",
        "speechScoreRange": speech_score_range or "未采集",
        "finalScoreRange": final_score_range,
        "videoMetrics": video_metrics or None,
        "speechMetrics": speech_metrics or None,
        "videoFeedback": video_feedback,
        "speechFeedback": speech_feedback,
        "coachAdvice": coach_advice,
        "mainProblem": str(review_result.get("mainProblem") or "结构较清楚，但部分措施还不够具体。"),
        "improvementAdvice": str(review_result.get("improvementAdvice") or "建议补充群众视角、责任分工和跟踪反馈机制。"),
        "optimizedAnswer": str(review_result.get("optimizedAnswer") or review_result.get("rawText") or ""),
    }
    with get_connection() as conn:
        conn.execute(
            "UPDATE interview_practice_records SET ai_review = ?, score_range = ?, updated_at = ? WHERE id = ? AND user_id = ?",
            (encode_json(review), final_score_range, now_text(), record_id, user_id),
        )
    return ok(review)


# ============================================================================
# Interview Video Upload & Retrieval
# ============================================================================

from fastapi import UploadFile, File
from pathlib import Path

# Use database.DB_PATH's parent as base directory
_VIDEO_DB_PATH = Path(__file__).resolve().parents[1] / "data"
INTERVIEW_VIDEOS_DIR = _VIDEO_DB_PATH / "interview_videos"
INTERVIEW_VIDEOS_DIR.mkdir(parents=True, exist_ok=True)


@app.post("/api/v1/interview/videos/{record_id}")
async def upload_interview_video(
    record_id: int,
    video: UploadFile = File(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Upload interview video file for a practice record."""
    user_id = current_user_id(current_user)

    # Verify record exists and belongs to user
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id FROM interview_practice_records WHERE id = ? AND user_id = ?",
            (record_id, user_id),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="面试记录不存在")

    # Save video file
    video_filename = f"{record_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.webm"
    video_path = INTERVIEW_VIDEOS_DIR / video_filename

    content = await video.read()
    with open(video_path, "wb") as f:
        f.write(content)

    # Save video metadata to database
    current = now_text()
    with get_connection() as conn:
        # Check if video record already exists
        existing = conn.execute(
            "SELECT id FROM interview_videos WHERE record_id = ?",
            (record_id,),
        ).fetchone()

        if existing:
            conn.execute(
                "UPDATE interview_videos SET video_path = ?, created_at = ? WHERE record_id = ?",
                (str(video_path), current, record_id),
            )
        else:
            conn.execute(
                """
                INSERT INTO interview_videos (record_id, video_path, created_at)
                VALUES (?, ?, ?)
                """,
                (record_id, str(video_path), current),
            )

        # Update record to indicate video exists
        conn.execute(
            "UPDATE interview_practice_records SET has_video = 1, updated_at = ? WHERE id = ?",
            (current, record_id),
        )

    return ok({"videoPath": video_filename, "recordId": record_id})


@app.get("/api/v1/interview/videos/{record_id}")
def get_interview_video(
    record_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Get interview video metadata for a practice record."""
    user_id = current_user_id(current_user)

    with get_connection() as conn:
        # Verify record exists and belongs to user
        record = conn.execute(
            "SELECT * FROM interview_practice_records WHERE id = ? AND user_id = ?",
            (record_id, user_id),
        ).fetchone()
        if not record:
            raise HTTPException(status_code=404, detail="面试记录不存在")

        # Get video metadata
        video = conn.execute(
            "SELECT * FROM interview_videos WHERE record_id = ?",
            (record_id,),
        ).fetchone()

    if not video:
        return ok({"hasVideo": False, "videoPath": None})

    video_dict = dict(video)
    video_dict["hasVideo"] = True

    return ok(video_dict)


@app.get("/api/v1/interview/history-stats")
def get_interview_history_stats(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Get interview history statistics for trend analysis."""
    user_id = current_user_id(current_user)

    with get_connection() as conn:
        # Get recent records with video metrics
        records = conn.execute(
            """
            SELECT id, score_range, video_score_range, video_metrics, practiced_at
            FROM interview_practice_records
            WHERE user_id = ? AND ai_review IS NOT NULL
            ORDER BY practiced_at DESC
            LIMIT 20
            """,
            (user_id,),
        ).fetchall()

    stats = {
        "totalRecords": len(records),
        "averageScore": 0,
        "averageVideoScore": 0,
        "trend": [],
    }

    scores = []
    video_scores = []
    trend_data = []

    for record in records:
        record_dict = dict(record)

        # Parse text score
        if record_dict.get("score_range"):
            score = parse_score_range(record_dict["score_range"])
            scores.append(score)

        # Parse video score
        video_metrics = decode_json(record_dict.get("video_metrics"), {})
        if video_metrics:
            video_score = video_metrics.get("overall", 0)
            video_scores.append(video_score)

        # Add to trend
        trend_data.append({
            "date": record_dict.get("practiced_at", ""),
            "score": parse_score_range(record_dict.get("score_range", "75-80分")),
            "videoScore": video_metrics.get("overall", 0) if video_metrics else 0,
        })

    if scores:
        stats["averageScore"] = round(sum(scores) / len(scores), 1)
    if video_scores:
        stats["averageVideoScore"] = round(sum(video_scores) / len(video_scores), 1)
    stats["trend"] = list(reversed(trend_data))  # Oldest first for chart

    return ok(stats)


@app.get("/api/v1/professional/questions")
def list_professional_questions(
    subject: str | None = None,
    pageNum: int = 1,
    pageSize: int = 20,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    page_num, page_size, offset = limit_page(pageNum, pageSize)
    user_id = current_user_id(current_user)
    params: list[Any] = [user_id]
    where = "WHERE deleted = 0 AND (user_id = 0 OR user_id = ?)"
    if subject:
        where += " AND subject = ?"
        params.append(subject)
    with get_connection() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM professional_subject_questions {where}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM professional_subject_questions {where} ORDER BY id DESC LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()
    return page([normalize_professional_question(dict(row)) for row in rows], total, page_num, page_size)


@app.post("/api/v1/professional/questions")
def create_professional_question(
    payload: dict[str, Any] = Body(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    required = ["subject", "knowledge_point", "stem", "answer", "explanation"]
    if any(not payload.get(field) for field in required):
        raise HTTPException(status_code=400, detail="专业科目题目字段不完整")
    current = now_text()
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO professional_subject_questions (
                user_id, subject, knowledge_point, stem, options, answer,
                explanation, difficulty, source, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                payload["subject"],
                payload["knowledge_point"],
                payload["stem"],
                encode_json(payload.get("options") or []),
                payload["answer"],
                payload["explanation"],
                payload.get("difficulty", "中等"),
                payload.get("source", "个人整理"),
                current,
                current,
            ),
        )
        row = conn.execute("SELECT * FROM professional_subject_questions WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return ok(normalize_professional_question(dict(row)))


@app.post("/api/v1/professional/practice-records")
def create_professional_record(
    payload: dict[str, Any] = Body(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    question_id = int(payload.get("question_id") or payload.get("questionId") or 0)
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        question = conn.execute(
            """
            SELECT * FROM professional_subject_questions
            WHERE id = ? AND deleted = 0 AND (user_id = 0 OR user_id = ?)
            """,
            (question_id, user_id),
        ).fetchone()
        question_dict = require_record(row_to_dict(question), "专业科目题目不存在")
        user_answer = payload.get("user_answer") or payload.get("userAnswer")
        is_correct = 1 if user_answer == question_dict["answer"] else 0
        current = now_text()
        cursor = conn.execute(
            """
            INSERT INTO professional_practice_records (
                user_id, question_id, subject, knowledge_point, user_answer, is_correct,
                time_spent_seconds, practiced_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                question_id,
                question_dict["subject"],
                question_dict["knowledge_point"],
                user_answer,
                is_correct,
                int(payload.get("time_spent_seconds") or payload.get("timeSpentSeconds") or 0),
                current,
                current,
                current,
            ),
        )
    return ok(
        {
            "id": cursor.lastrowid,
            "isCorrect": bool(is_correct),
            "answer": question_dict["answer"],
            "explanation": question_dict["explanation"],
        }
    )


@app.get("/api/v1/professional/practice-records")
def list_professional_records(
    pageNum: int = 1,
    pageSize: int = 20,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    page_num, page_size, offset = limit_page(pageNum, pageSize)
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM professional_practice_records WHERE user_id = ?",
            (user_id,),
        ).fetchone()[0]
        rows = conn.execute(
            "SELECT * FROM professional_practice_records WHERE user_id = ? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user_id, page_size, offset),
        ).fetchall()
    return page(rows_to_dicts(rows), total, page_num, page_size)


@app.get("/api/v1/professional/notes")
def list_professional_notes(
    subject: str | None = None,
    pageNum: int = 1,
    pageSize: int = 20,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    page_num, page_size, offset = limit_page(pageNum, pageSize)
    user_id = current_user_id(current_user)
    params: list[Any] = [user_id]
    where = "WHERE deleted = 0 AND user_id = ?"
    if subject:
        where += " AND subject = ?"
        params.append(subject)
    with get_connection() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM professional_notes {where}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM professional_notes {where} ORDER BY favorite DESC, id DESC LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()
    return page(rows_to_dicts(rows), total, page_num, page_size)


@app.post("/api/v1/professional/notes")
def create_professional_note(
    payload: dict[str, Any] = Body(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    if not payload.get("subject") or not payload.get("title") or not payload.get("content"):
        raise HTTPException(status_code=400, detail="专业科目速记卡字段不完整")
    current = now_text()
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO professional_notes (
                user_id, subject, title, content, source, favorite, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                payload["subject"],
                payload["title"],
                payload["content"],
                payload.get("source", "个人整理"),
                1 if payload.get("favorite", True) else 0,
                current,
                current,
            ),
        )
        row = conn.execute("SELECT * FROM professional_notes WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return ok(row_to_dict(row))


@app.post("/api/v1/professional/questions/{question_id}/ai-explain")
async def ai_explain_professional(
    question_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT * FROM professional_subject_questions
            WHERE id = ? AND deleted = 0 AND (user_id = 0 OR user_id = ?)
            """,
            (question_id, user_id),
        ).fetchone()
    question = require_record(row_to_dict(row), "专业科目题目不存在")
    reply = await call_deepseek(
        "专业科目讲解",
        f"请讲解这道{question['subject']}题：{question['stem']}",
        user_id=user_id,
    )
    return ok({"explanation": reply, "knowledgePoint": question["knowledge_point"]})


@app.get("/api/v1/study-plans/today")
def today_plan(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT * FROM study_plans
            WHERE plan_date = ? AND deleted = 0 AND user_id = ?
            ORDER BY id DESC LIMIT 1
            """,
            (today_text(), user_id),
        ).fetchone()
    plan_data = require_record(row_to_dict(row), "今日计划不存在")
    plan_data["tasks"] = decode_json(plan_data.get("tasks"), [])
    return ok(plan_data)


@app.post("/api/v1/study-plans/ai-generate")
async def generate_plan(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    default_tasks = [
        {"title": "图推专项 20 题", "module": "行测", "done": False},
        {"title": "逻辑判断 10 题", "module": "行测", "done": False},
        {"title": "资料分析 10 题", "module": "行测", "done": False},
        {"title": "申论小题 1 道", "module": "申论", "done": False},
        {"title": "错题复盘 20 分钟", "module": "复盘", "done": False},
    ]
    plan_result = await call_deepseek_json(
        "每日计划",
        "请根据图推薄弱、申论需要素材积累的情况生成今日学习计划，返回字段：tasks、aiSuggestion。tasks 每项包含 title、module、done。",
        {
            "tasks": default_tasks,
            "aiSuggestion": "今天优先完成图推专项、资料分析限时训练、申论小题和错题复盘。",
        },
        user_id=user_id,
    )
    tasks = default_tasks
    raw_tasks = plan_result.get("tasks")
    if isinstance(raw_tasks, list) and raw_tasks:
        tasks = [
            {
                "title": str(item.get("title") or item.get("task") or "未命名任务"),
                "module": str(item.get("module") or "综合"),
                "done": bool(item.get("done", False)),
            }
            for item in raw_tasks
            if isinstance(item, dict)
        ] or default_tasks
    ai_suggestion = str(plan_result.get("aiSuggestion") or plan_result.get("ai_suggestion") or plan_result.get("rawText") or "")
    current = now_text()
    with get_connection() as conn:
        conn.execute(
            "UPDATE study_plans SET deleted = 1 WHERE plan_date = ? AND user_id = ?",
            (today_text(), user_id),
        )
        cursor = conn.execute(
            """
            INSERT INTO study_plans (
                user_id, plan_date, plan_type, tasks, ai_suggestion,
                completion_status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, today_text(), "每日", encode_json(tasks), ai_suggestion, "进行中", current, current),
        )
        row = conn.execute("SELECT * FROM study_plans WHERE id = ?", (cursor.lastrowid,)).fetchone()
    result = row_to_dict(row)
    result["tasks"] = decode_json(result.get("tasks"), [])
    return ok(result)


@app.patch("/api/v1/study-plans/{plan_id}/status")
def update_plan_status(
    plan_id: int,
    payload: StudyPlanStatusPayload,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    data = payload.to_payload()
    status = data.get("completion_status") or "已完成"
    tasks = data.get("tasks")
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        if tasks is not None:
            conn.execute(
                """
                UPDATE study_plans
                SET completion_status = ?, tasks = ?, updated_at = ?
                WHERE id = ? AND user_id = ? AND deleted = 0
                """,
                (status, encode_json(tasks), now_text(), plan_id, user_id),
            )
        else:
            conn.execute(
                """
                UPDATE study_plans
                SET completion_status = ?, updated_at = ?
                WHERE id = ? AND user_id = ? AND deleted = 0
                """,
                (status, now_text(), plan_id, user_id),
            )
        row = conn.execute(
            "SELECT * FROM study_plans WHERE id = ? AND user_id = ? AND deleted = 0",
            (plan_id, user_id),
        ).fetchone()
    result = require_record(row_to_dict(row), "学习计划不存在")
    result["tasks"] = decode_json(result.get("tasks"), [])
    return ok(result)


@app.post("/api/v1/study-reviews")
def create_study_review(
    payload: dict[str, Any] = Body(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    current = now_text()
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO study_reviews (
                user_id, review_date, review_type, completed_tasks, problems,
                adjustments, next_focus, ai_summary, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                payload.get("review_date") or payload.get("reviewDate") or today_text(),
                payload.get("review_type") or payload.get("reviewType") or "每日",
                payload.get("completed_tasks") or payload.get("completedTasks"),
                payload.get("problems"),
                payload.get("adjustments"),
                payload.get("next_focus") or payload.get("nextFocus"),
                payload.get("ai_summary") or payload.get("aiSummary"),
                current,
                current,
            ),
        )
        row = conn.execute("SELECT * FROM study_reviews WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return ok(row_to_dict(row))


@app.get("/api/v1/study-reviews/weekly")
def weekly_review(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM study_reviews WHERE deleted = 0 AND user_id = ? ORDER BY id DESC LIMIT 7",
            (user_id,),
        ).fetchall()
    return ok(
        {
            "records": rows_to_dicts(rows),
            "summary": "本周重点观察图推正确率、申论要点完整度和计划完成率。",
        }
    )


@app.get("/api/v1/study-reviews")
def list_study_reviews(
    pageNum: int = 1,
    pageSize: int = 20,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    page_num, page_size, offset = limit_page(pageNum, pageSize)
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM study_reviews WHERE deleted = 0 AND user_id = ?",
            (user_id,),
        ).fetchone()[0]
        rows = conn.execute(
            "SELECT * FROM study_reviews WHERE deleted = 0 AND user_id = ? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user_id, page_size, offset),
        ).fetchall()
    return page(rows_to_dicts(rows), total, page_num, page_size)


@app.put("/api/v1/study-reviews/{review_id}")
def update_study_review(
    review_id: int,
    payload: StudyReviewPayload,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    data = payload.to_payload()
    allowed = [
        "review_date",
        "review_type",
        "completed_tasks",
        "problems",
        "adjustments",
        "next_focus",
        "ai_summary",
    ]
    fields = [field for field in allowed if field in data]
    if not fields:
        raise HTTPException(status_code=400, detail="没有可更新字段")
    values = [data[field] for field in fields]
    set_sql = ", ".join([f"{field} = ?" for field in fields])
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        conn.execute(
            f"UPDATE study_reviews SET {set_sql}, updated_at = ? WHERE id = ? AND user_id = ? AND deleted = 0",
            [*values, now_text(), review_id, user_id],
        )
        row = conn.execute(
            "SELECT * FROM study_reviews WHERE id = ? AND user_id = ? AND deleted = 0",
            (review_id, user_id),
        ).fetchone()
    return ok(require_record(row_to_dict(row)))


@app.delete("/api/v1/study-reviews/{review_id}")
def delete_study_review(
    review_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        cursor = conn.execute(
            "UPDATE study_reviews SET deleted = 1, updated_at = ? WHERE id = ? AND user_id = ?",
            (now_text(), review_id, user_id),
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="复盘记录不存在")
    return ok(True)


@app.get("/api/v1/ai-coach/today-advice")
async def today_advice(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    raw = await call_deepseek("AI 教练", "请根据当前备考状态给出今日建议。", user_id=current_user_id(current_user))
    return ok({"advice": raw})


@app.post("/api/v1/ai-coach/chat")
async def coach_chat(
    payload: CoachChatPayload,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    message = payload.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="消息不能为空")
    reply = await call_deepseek(payload.scene or "学习教练", message, user_id=current_user_id(current_user))
    return ok({"reply": reply})


@app.get("/api/v1/system/export")
def export_system_data(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    exported_tables: dict[str, list[dict[str, Any]]] = {}
    with get_connection() as conn:
        for table_name, config in EXPORT_TABLES.items():
            where, params = append_user_scope(config["where"], config.get("scope", "public"), user_id)
            rows = conn.execute(f"SELECT * FROM {table_name} {where} ORDER BY id", params).fetchall()
            exported_tables[table_name] = decode_export_rows(rows_to_dicts(rows), config["json_columns"])
        ai_logs = conn.execute(
            """
            SELECT id, scene, model_name, success, error_message, latency_ms, created_at
            FROM ai_call_logs
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 200
            """,
            (user_id,),
        ).fetchall()
    return ok(
        {
            "exportedAt": now_text(),
            "database": "SQLite",
            "user": public_user(current_user),
            "tables": exported_tables,
            "aiCallLogsSummary": rows_to_dicts(ai_logs),
            "notice": "导出结果不包含 DeepSeek API Key，也不导出 AI 调用的完整请求和响应正文。",
        }
    )


@app.get("/api/v1/dashboard")
def dashboard(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    user_id = current_user_id(current_user)
    with get_connection() as conn:
        positions = conn.execute("SELECT COUNT(*) FROM positions WHERE deleted = 0 AND user_id = ?", (user_id,)).fetchone()[0]
        announcements = conn.execute("SELECT COUNT(*) FROM announcements WHERE deleted = 0 AND user_id = ?", (user_id,)).fetchone()[0]
        materials = conn.execute("SELECT COUNT(*) FROM materials WHERE deleted = 0 AND user_id = ?", (user_id,)).fetchone()[0]
        records = conn.execute("SELECT COUNT(*) FROM xingce_practice_records WHERE user_id = ?", (user_id,)).fetchone()[0]
        correct = conn.execute("SELECT COUNT(*) FROM xingce_practice_records WHERE is_correct = 1 AND user_id = ?", (user_id,)).fetchone()[0]
        shenlun = conn.execute("SELECT COUNT(*) FROM shenlun_answers WHERE user_id = ?", (user_id,)).fetchone()[0]
        mocks = conn.execute("SELECT COUNT(*) FROM mock_exams WHERE deleted = 0 AND user_id = ?", (user_id,)).fetchone()[0]
        professional_questions = conn.execute(
            "SELECT COUNT(*) FROM professional_subject_questions WHERE deleted = 0 AND (user_id = 0 OR user_id = ?)",
            (user_id,),
        ).fetchone()[0]
        professional_records = conn.execute("SELECT COUNT(*) FROM professional_practice_records WHERE user_id = ?", (user_id,)).fetchone()[0]
        reviews = conn.execute("SELECT COUNT(*) FROM study_reviews WHERE deleted = 0 AND user_id = ?", (user_id,)).fetchone()[0]
        announcement_rows = conn.execute(
            "SELECT * FROM announcements WHERE deleted = 0 AND reminder_enabled = 1 AND user_id = ?",
            (user_id,),
        ).fetchall()
    upcoming_reminders = build_announcement_reminders(rows_to_dicts(announcement_rows), 30)
    accuracy = round(correct / records * 100, 1) if records else 0
    return ok(
        {
            "positions": positions,
            "announcements": announcements,
            "upcomingReminders": len(upcoming_reminders),
            "materials": materials,
            "xingceRecords": records,
            "xingceAccuracy": accuracy,
            "shenlunAnswers": shenlun,
            "mockExams": mocks,
            "professionalQuestions": professional_questions,
            "professionalRecords": professional_records,
            "studyReviews": reviews,
            "today": date.today().isoformat(),
        }
    )


@app.get("/api/v1/knowledge/items")
def list_knowledge_items(
    category: str | None = None,
    keyword: str | None = None,
    pageNum: int = Query(1),
    pageSize: int = Query(20),
) -> dict[str, Any]:
    """获取知识库条目列表，支持分类筛选和关键词搜索。"""
    page_num, page_size, offset = limit_page(pageNum, pageSize)
    params: list[Any] = []
    where = "WHERE 1=1"
    if category:
        where += " AND category = ?"
        params.append(category)
    if keyword:
        where += " AND (title LIKE ? OR content LIKE ? OR tags LIKE ?)"
        keyword_pattern = f"%{keyword}%"
        params.extend([keyword_pattern, keyword_pattern, keyword_pattern])
    with get_connection() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM knowledge_items {where}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM knowledge_items {where} ORDER BY id DESC LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()
    records = []
    for row in rows:
        item = dict(row)
        item["tags"] = decode_json(item.get("tags"), [])
        records.append(item)
    return page(records, total, page_num, page_size)


@app.get("/api/v1/knowledge/items/{item_id}")
def get_knowledge_item(item_id: int) -> dict[str, Any]:
    """获取单个知识库条目详情。"""
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM knowledge_items WHERE id = ?", (item_id,)).fetchone()
    item = require_record(row_to_dict(row), "知识条目不存在")
    item["tags"] = decode_json(item.get("tags"), [])
    return ok(item)


@app.get("/api/v1/knowledge/categories")
def list_knowledge_categories() -> dict[str, Any]:
    """获取知识库分类列表。"""
    categories = [
        {"key": "行测", "label": "行测", "desc": "言语理解、判断推理、数量关系、资料分析"},
        {"key": "申论", "label": "申论", "desc": "归纳概括、综合分析、贯彻执行、文章写作"},
        {"key": "面试", "label": "面试", "desc": "综合分析、组织管理、应急应变、人际关系"},
        {"key": "选岗流程", "label": "选岗流程", "desc": "公告解读、岗位筛选、报名流程"},
        {"key": "体检政审", "label": "体检政审", "desc": "体检标准、政审流程、注意事项"},
        {"key": "体制内认知", "label": "体制内认知", "desc": "工作日常、晋升发展、待遇福利"},
        {"key": "其他", "label": "其他", "desc": "其他备考相关资料"},
    ]
    with get_connection() as conn:
        counts = conn.execute(
            "SELECT category, COUNT(*) AS count FROM knowledge_items GROUP BY category"
        ).fetchall()
        count_map = {row["category"]: row["count"] for row in counts}
    result = [
        {**cat, "count": count_map.get(cat["key"], 0)} for cat in categories
    ]
    return ok({"categories": result, "total": sum(count_map.values())})


@app.get("/api/v1/knowledge/stats")
def get_knowledge_stats() -> dict[str, Any]:
    """获取知识库统计数据，用于数据可视化。"""
    with get_connection() as conn:
        # 分类分布
        category_dist = rows_to_dicts(conn.execute("""
            SELECT category as name, COUNT(*) as value
            FROM knowledge_items
            GROUP BY category
            ORDER BY value DESC
        """).fetchall())

        # 模块分布 (Top 10)
        module_dist = rows_to_dicts(conn.execute("""
            SELECT module as name, COUNT(*) as value
            FROM knowledge_items
            WHERE module IS NOT NULL
            GROUP BY module
            ORDER BY value DESC
            LIMIT 10
        """).fetchall())

        # 层级分布
        level_dist = rows_to_dicts(conn.execute("""
            SELECT CONCAT('Level ', level) as name, COUNT(*) as value
            FROM knowledge_items
            GROUP BY level
            ORDER BY level
        """).fetchall())

        # 来源分布
        source_dist = rows_to_dicts(conn.execute("""
            SELECT source_type as name, COUNT(*) as value
            FROM knowledge_items
            GROUP BY source_type
            ORDER BY value DESC
        """).fetchall())

        # 总数
        total = conn.execute("SELECT COUNT(*) FROM knowledge_items").fetchone()[0]

    return ok({
        "category_distribution": category_dist,
        "module_distribution": module_dist,
        "level_distribution": level_dist,
        "source_distribution": source_dist,
        "total": total
    })


@app.post("/api/v1/knowledge/items")
def create_knowledge_item(
    payload: KnowledgeItemPayload,
    current_user: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    """创建知识库条目（管理员权限）。"""
    data = payload.to_payload()
    if not data.get("title"):
        raise HTTPException(status_code=400, detail="标题不能为空")
    current = now_text()
    tags_json = json.dumps(data.get("tags") or [], ensure_ascii=False) if data.get("tags") else "[]"
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO knowledge_items (
                title, category, content, tags, difficulty, exam_frequency,
                source_type, attachment_path, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["title"],
                data.get("category"),
                data.get("content"),
                tags_json,
                data.get("difficulty"),
                data.get("exam_frequency"),
                data.get("source_type") or "manual",
                data.get("attachment_path"),
                current,
                current,
            ),
        )
        row = conn.execute("SELECT * FROM knowledge_items WHERE id = ?", (cursor.lastrowid,)).fetchone()
    item = row_to_dict(row)
    item["tags"] = decode_json(item.get("tags"), [])
    return ok(item)


@app.put("/api/v1/knowledge/items/{item_id}")
def update_knowledge_item(
    item_id: int,
    payload: KnowledgeItemPayload,
    current_user: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    """更新知识库条目（管理员权限）。"""
    data = payload.to_payload()
    allowed = [
        "title",
        "category",
        "content",
        "tags",
        "difficulty",
        "exam_frequency",
        "source_type",
        "attachment_path",
    ]
    fields = [field for field in allowed if field in data]
    if not fields:
        raise HTTPException(status_code=400, detail="没有可更新字段")
    values = []
    for field in fields:
        if field == "tags":
            values.append(json.dumps(data[field] or [], ensure_ascii=False) if data[field] else "[]")
        else:
            values.append(data[field])
    set_sql = ", ".join([f"{field} = ?" for field in fields])
    with get_connection() as conn:
        conn.execute(
            f"UPDATE knowledge_items SET {set_sql}, updated_at = ? WHERE id = ? AND deleted = 0",
            [*values, now_text(), item_id],
        )
        row = conn.execute(
            "SELECT * FROM knowledge_items WHERE id = ? AND deleted = 0",
            (item_id,),
        ).fetchone()
    item = require_record(row_to_dict(row), "知识条目不存在")
    item["tags"] = decode_json(item.get("tags"), [])
    return ok(item)


@app.delete("/api/v1/knowledge/items/{item_id}")
def delete_knowledge_item(
    item_id: int,
    current_user: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    """删除知识库条目（管理员权限）。"""
    with get_connection() as conn:
        cursor = conn.execute(
            "UPDATE knowledge_items SET deleted = 1, updated_at = ? WHERE id = ?",
            (now_text(), item_id),
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="知识条目不存在")
    return ok(True)


@app.get("/api/v1/learning/trend")
def get_learning_trend(days: int = Query(30), current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    """获取学习趋势数据，用于折线图。"""
    user_id = int(current_user["id"])
    end_date = date.today()
    start_date = end_date - timedelta(days=days)

    with get_connection() as conn:
        # 行测训练趋势
        xingce_trend = rows_to_dicts(conn.execute("""
            SELECT practiced_at as date, COUNT(*) as count, SUM(is_correct) as correct
            FROM xingce_practice_records
            WHERE user_id = ? AND practiced_at >= ?
            GROUP BY practiced_at
            ORDER BY practiced_at
        """, (user_id, start_date.isoformat())).fetchall())

        # 申论提交趋势
        shenlun_trend = rows_to_dicts(conn.execute("""
            SELECT submitted_at as date, COUNT(*) as count
            FROM shenlun_answers
            WHERE user_id = ? AND submitted_at >= ?
            GROUP BY submitted_at
            ORDER BY submitted_at
        """, (user_id, start_date.isoformat())).fetchall())

        # 学习复盘趋势
        review_trend = rows_to_dicts(conn.execute("""
            SELECT review_date as date, COUNT(*) as count
            FROM study_reviews
            WHERE user_id = ? AND review_date >= ?
            GROUP BY review_date
            ORDER BY review_date
        """, (user_id, start_date.isoformat())).fetchall())

    # 生成日期序列
    trend_data = []
    for i in range(days):
        current_date = (start_date + timedelta(days=i)).isoformat()

        # 行测数据
        xingce_record = next((r for r in xingce_trend if r["date"] == current_date), None)
        xingce_count = xingce_record["count"] if xingce_record else 0
        xingce_correct = xingce_record["correct"] if xingce_record else 0
        xingce_accuracy = round(xingce_correct / xingce_count * 100, 1) if xingce_count > 0 else 0

        # 申论数据
        shenlun_record = next((r for r in shenlun_trend if r["date"] == current_date), None)
        shenlun_count = shenlun_record["count"] if shenlun_record else 0

        # 复盘数据
        review_record = next((r for r in review_trend if r["date"] == current_date), None)
        review_count = review_record["count"] if review_record else 0

        trend_data.append({
            "name": current_date[-5:] if i > 0 else current_date[-5:],
            "date": current_date,
            "xingce_count": xingce_count,
            "xingce_accuracy": xingce_accuracy,
            "shenlun_count": shenlun_count,
            "review_count": review_count,
            "total_study": xingce_count + shenlun_count + review_count
        })

    return ok({
        "trend": trend_data,
        "days": days,
        "summary": {
            "total_xingce": sum(t["xingce_count"] for t in trend_data),
            "total_shenlun": sum(t["shenlun_count"] for t in trend_data),
            "total_reviews": sum(t["review_count"] for t in trend_data),
            "avg_accuracy": round(sum(t["xingce_accuracy"] for t in trend_data) / days, 1)
        }
    })


@app.get("/api/v1/xingce/module-stats")
def get_xingce_module_stats(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    """获取行测模块统计，用于柱状图。"""
    user_id = int(current_user["id"])

    with get_connection() as conn:
        # 模块正确率统计
        module_stats = rows_to_dicts(conn.execute("""
            SELECT module, sub_module,
                   COUNT(*) as total,
                   SUM(is_correct) as correct,
                   AVG(time_spent_seconds) as avg_time
            FROM xingce_practice_records
            WHERE user_id = ?
            GROUP BY module, sub_module
            ORDER BY total DESC
        """, (user_id,)).fetchall())

        # 计算正确率
        for stat in module_stats:
            stat["accuracy"] = round(stat["correct"] / stat["total"] * 100, 1) if stat["total"] > 0 else 0
            stat["avg_time"] = round(stat["avg_time"] or 0, 1)
            stat["name"] = f"{stat['module']}/{stat['sub_module']}" if stat['sub_module'] else stat['module']

        # 模块总览
        module_overview = rows_to_dicts(conn.execute("""
            SELECT module,
                   COUNT(*) as total,
                   SUM(is_correct) as correct
            FROM xingce_practice_records
            WHERE user_id = ?
            GROUP BY module
            ORDER BY total DESC
        """, (user_id,)).fetchall())

        for stat in module_overview:
            stat["accuracy"] = round(stat["correct"] / stat["total"] * 100, 1) if stat["total"] > 0 else 0
            stat["name"] = stat["module"]
            stat["value"] = stat["accuracy"]

    return ok({
        "module_stats": module_stats,
        "module_overview": module_overview
    })


@app.get("/api/v1/questions/stats")
def get_question_bank_stats() -> dict[str, Any]:
    """获取题库统计数据。"""
    with get_connection() as conn:
        # 行测题库统计
        xingce_total = conn.execute("SELECT COUNT(*) FROM xingce_questions WHERE deleted = 0").fetchone()[0]
        xingce_modules = rows_to_dicts(conn.execute("""
            SELECT module as name, COUNT(*) as value
            FROM xingce_questions
            WHERE deleted = 0
            GROUP BY module
            ORDER BY value DESC
        """).fetchall())

        # 申论题库统计
        shenlun_total = conn.execute("SELECT COUNT(*) FROM shenlun_questions WHERE deleted = 0").fetchone()[0]
        shenlun_types = rows_to_dicts(conn.execute("""
            SELECT question_type as name, COUNT(*) as value
            FROM shenlun_questions
            WHERE deleted = 0
            GROUP BY question_type
            ORDER BY value DESC
        """).fetchall())

        # 面试题库统计
        interview_total = conn.execute("SELECT COUNT(*) FROM interview_questions WHERE deleted = 0").fetchone()[0]
        interview_types = rows_to_dicts(conn.execute("""
            SELECT question_type as name, COUNT(*) as value
            FROM interview_questions
            WHERE deleted = 0
            GROUP BY question_type
            ORDER BY value DESC
        """).fetchall())

        # 专业科目题库统计
        professional_total = conn.execute("SELECT COUNT(*) FROM professional_subject_questions WHERE deleted = 0").fetchone()[0]
        professional_subjects = rows_to_dicts(conn.execute("""
            SELECT subject as name, COUNT(*) as value
            FROM professional_subject_questions
            WHERE deleted = 0
            GROUP BY subject
            ORDER BY value DESC
        """).fetchall())

        # 知识库条目统计
        knowledge_total = conn.execute("SELECT COUNT(*) FROM knowledge_items").fetchone()[0]

    return ok({
        "xingce": {
            "total": xingce_total,
            "modules": xingce_modules
        },
        "shenlun": {
            "total": shenlun_total,
            "types": shenlun_types
        },
        "interview": {
            "total": interview_total,
            "types": interview_types
        },
        "professional": {
            "total": professional_total,
            "subjects": professional_subjects
        },
        "knowledge": {
            "total": knowledge_total
        },
        "summary": {
            "total_questions": xingce_total + shenlun_total + interview_total + professional_total,
            "total_knowledge": knowledge_total
        }
    })


# ============================================================================
# Question Bank Import API
# ============================================================================

import json as _json
import io as io_
import openpyxl
from fastapi import UploadFile, File as FileType
from tempfile import NamedTemporaryFile
try:
    from docx import Document as DocxDocument
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False
try:
    import fitz  # PyMuPDF
    HAS_PDF = True
except ImportError:
    HAS_PDF = False


# Supported question table -> required fields mapping
QUESTION_TABLE_SCHEMA = {
    "xingce_questions": {
        "required": ["module", "sub_module", "question_type", "stem", "options", "answer", "explanation", "difficulty"],
        "defaults": {"source": "用户导入"},
        "json_columns": ["options"],
        "insert_sql": """
            INSERT INTO xingce_questions (
                module, sub_module, question_type, stem, options, answer,
                explanation, difficulty, source, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
    },
    "shenlun_questions": {
        "required": ["question_type", "material", "requirement", "word_limit"],
        "defaults": {"source": "用户导入", "word_limit": 200},
        "json_columns": ["scoring_points"],
        "insert_sql": """
            INSERT INTO shenlun_questions (
                question_type, material, requirement, word_limit, reference_answer,
                scoring_points, source, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
    },
    "interview_questions": {
        "required": ["question_type", "title", "content"],
        "defaults": {"source": "用户导入", "difficulty": "中等"},
        "json_columns": [],
        "insert_sql": """
            INSERT INTO interview_questions (
                question_type, title, content, reference_points, difficulty,
                source, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
    },
    "professional_subject_questions": {
        "required": ["subject", "knowledge_point", "stem", "answer", "explanation"],
        "defaults": {"source": "用户导入", "difficulty": "中等"},
        "json_columns": ["options"],
        "insert_sql": """
            INSERT INTO professional_subject_questions (
                user_id, subject, knowledge_point, stem, options, answer,
                explanation, difficulty, source, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
    },
    "politics_hotspots": {
        "required": ["title", "category"],
        "defaults": {"source": "用户导入"},
        "json_columns": [],
        "insert_sql": """
            INSERT INTO politics_hotspots (
                title, category, plain_explanation, policy_background,
                shenlun_angles, interview_angles, essay_points, golden_sentences,
                possible_exam_methods, source, published_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
    },
}


def _validate_question_row(table_name: str, row: dict[str, Any]) -> list[str]:
    """Validate a single question row, return list of error messages."""
    errors: list[str] = []
    schema = QUESTION_TABLE_SCHEMA[table_name]
    for field in schema["required"]:
        val = row.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            errors.append(f"缺少必填字段: {field}")
    return errors


def _normalize_row_for_insert(table_name: str, row: dict[str, Any], user_id: int) -> tuple[list[Any], list[str]]:
    """Normalize a row dict into values list for the insert SQL. Returns (values, errors)."""
    schema = QUESTION_TABLE_SCHEMA[table_name]
    errors = _validate_question_row(table_name, row)
    if errors:
        return [], errors

    current = now_text()
    defaults = schema["defaults"]

    if table_name == "xingce_questions":
        options = row.get("options", [])
        if isinstance(options, str):
            try:
                options = _json.loads(options)
            except _json.JSONDecodeError:
                options = [s.strip() for s in options.split("|") if s.strip()]
        values = [
            row.get("module", ""),
            row.get("sub_module", ""),
            row.get("question_type", ""),
            row.get("stem", ""),
            encode_json(options),
            row.get("answer", ""),
            row.get("explanation", ""),
            row.get("difficulty", defaults.get("difficulty", "中等")),
            row.get("source", defaults.get("source", "用户导入")),
            current,
            current,
        ]
    elif table_name == "shenlun_questions":
        scoring_points = row.get("scoring_points")
        if isinstance(scoring_points, str):
            try:
                scoring_points = _json.loads(scoring_points)
            except _json.JSONDecodeError:
                scoring_points = [s.strip() for s in scoring_points.split("|") if s.strip()]
        values = [
            row.get("question_type", ""),
            row.get("material", ""),
            row.get("requirement", ""),
            int(row.get("word_limit", defaults.get("word_limit", 200))),
            row.get("reference_answer", ""),
            encode_json(scoring_points) if scoring_points else None,
            row.get("source", defaults.get("source", "用户导入")),
            current,
            current,
        ]
    elif table_name == "interview_questions":
        values = [
            row.get("question_type", ""),
            row.get("title", ""),
            row.get("content", ""),
            row.get("reference_points", ""),
            row.get("difficulty", defaults.get("difficulty", "中等")),
            row.get("source", defaults.get("source", "用户导入")),
            current,
            current,
        ]
    elif table_name == "professional_subject_questions":
        options = row.get("options", [])
        if isinstance(options, str):
            try:
                options = _json.loads(options)
            except _json.JSONDecodeError:
                options = [s.strip() for s in options.split("|") if s.strip()]
        values = [
            user_id,
            row.get("subject", ""),
            row.get("knowledge_point", ""),
            row.get("stem", ""),
            encode_json(options) if options else "[]",
            row.get("answer", ""),
            row.get("explanation", ""),
            row.get("difficulty", defaults.get("difficulty", "中等")),
            row.get("source", defaults.get("source", "用户导入")),
            current,
            current,
        ]
    elif table_name == "politics_hotspots":
        values = [
            row.get("title", ""),
            row.get("category", ""),
            row.get("plain_explanation", ""),
            row.get("policy_background", ""),
            row.get("shenlun_angles", ""),
            row.get("interview_angles", ""),
            row.get("essay_points", ""),
            row.get("golden_sentences", ""),
            row.get("possible_exam_methods", ""),
            row.get("source", defaults.get("source", "用户导入")),
            row.get("published_at", today_text()),
            current,
            current,
        ]
    else:
        return [], [f"不支持的题目类型: {table_name}"]

    return values, []


def _parse_json_questions(content: str) -> list[dict[str, Any]]:
    """Parse JSON content into list of question dicts."""
    data = _json.loads(content)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        # Support wrapped format: {"questions": [...]}
        for key in ("questions", "data", "items", "records"):
            if key in data and isinstance(data[key], list):
                return data[key]
        return [data]
    raise ValueError("JSON 格式不正确，应为数组或包含数组的对象")


def _parse_excel_questions(content: bytes) -> list[dict[str, Any]]:
    """Parse Excel (.xlsx) content into list of question dicts."""
    wb = openpyxl.load_workbook_from_bytes(content)
    ws = wb.active
    rows_iter = ws.iter_rows(values_only=True)
    headers = next(rows_iter, None)
    if not headers:
        raise ValueError("Excel 文件为空或没有表头行")

    # Normalize headers: strip, lowercase, replace spaces with underscores
    normalized_headers = []
    for h in headers:
        h_str = str(h).strip() if h else ""
        # Support Chinese headers -> English field names
        header_map = {
            "模块": "module", "子模块": "sub_module", "题型": "question_type",
            "题干": "stem", "选项": "options", "答案": "answer",
            "解析": "explanation", "难度": "difficulty", "来源": "source",
            "材料": "material", "要求": "requirement", "字数限制": "word_limit",
            "参考答案": "reference_answer", "得分点": "scoring_points",
            "标题": "title", "内容": "content", "参考要点": "reference_points",
            "专业科目": "subject", "知识点": "knowledge_point",
            "分类": "category", "大白话解释": "plain_explanation",
            "政策背景": "policy_background", "申论角度": "shenlun_angles",
            "面试角度": "interview_angles", "分论点": "essay_points",
            "金句": "golden_sentences", "可能考法": "possible_exam_methods",
            "发布日期": "published_at",
        }
        mapped = header_map.get(h_str, h_str.lower().replace(" ", "_"))
        normalized_headers.append(mapped)

    results = []
    for row in rows_iter:
        item = {}
        for i, val in enumerate(row):
            if i < len(normalized_headers) and val is not None:
                item[normalized_headers[i]] = val
        if item:
            results.append(item)
    return results


def _parse_docx_questions(content: bytes) -> list[dict[str, Any]]:
    """Parse Word (.docx) content into list of question dicts.

    Supports two formats:
    1. Structured: Each question separated by blank line, fields like '题干:' / '选项:' / '答案:'
    2. Semi-structured: Plain text, one question per paragraph starting with digit/题号
    """
    if not HAS_DOCX:
        raise RuntimeError("python-docx 未安装，无法解析 Word 文件")

    doc = DocxDocument(io_.BytesIO(content))
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]

    # Try structured format first (field labels)
    questions = _parse_structured_text(paragraphs)
    if questions:
        return questions

    # Fallback: one paragraph = one simple question
    return [{"stem": p, "question_type": "问答题", "answer": ""} for p in paragraphs]


def _parse_pdf_questions(content: bytes) -> list[dict[str, Any]]:
    """Parse PDF content into list of question dicts.

    Uses PyMuPDF to extract text, then parses structured/semi-structured format.
    """
    if not HAS_PDF:
        raise RuntimeError("PyMuPDF 未安装，无法解析 PDF 文件")

    doc = fitz.open(stream=content, filetype="pdf")
    paragraphs = []
    for page in doc:
        text = page.get_text().strip()
        if text:
            paragraphs.extend(p.strip() for p in text.split("\n") if p.strip())
    doc.close()

    if not paragraphs:
        raise ValueError("PDF 文件中没有提取到文本内容")

    questions = _parse_structured_text(paragraphs)
    if questions:
        return questions
    return [{"stem": p, "question_type": "问答题", "answer": ""} for p in paragraphs]


def _parse_structured_text(paragraphs: list[str]) -> list[dict[str, Any]]:
    """Parse structured text blocks with field labels into question dicts.

    Detects patterns like:
      题号: 1
      题干: xxxx
      选项: A. xxx B. xxx
      答案: A
      解析: xxxx
    """
    questions: list[dict[str, Any]] = []
    current: dict[str, list[str]] = {}
    field_map = {
        "题干": "stem", "题目": "stem", "问题": "stem",
        "选项": "options", "答案": "answer", "正确答案": "answer",
        "解析": "explanation", "解答": "explanation",
        "类型": "question_type", "题型": "question_type",
        "难度": "difficulty", "来源": "source",
        "材料": "material", "要求": "requirement",
        "标题": "title", "内容": "content",
        "专业科目": "subject", "知识点": "knowledge_point",
        "分类": "category",
    }
    current_key = None

    for line in paragraphs:
        # Detect field label prefix
        matched_key = None
        for prefix, field in field_map.items():
            if line.startswith(prefix) and (len(prefix) < len(line) or line.endswith(":")):
                matched_key = field
                # Remove the prefix and colon
                line = line[len(prefix):].lstrip(":： \t")
                break

        if matched_key:
            current_key = matched_key
            if matched_key not in current:
                current[matched_key] = []
            if line:
                current[matched_key].append(line)
        elif current_key:
            # Continuation of previous field
            current[current_key].append(line)
        elif line and not line.startswith("第") and not line.startswith("—"):
            # Check if line starts with a number (question number)
            if any(line.startswith(f"{i}.") or line.startswith(f"{i}、") for i in range(1, 100)):
                if current and "stem" in current:
                    questions.append(_normalize_parsed_item(current))
                current = {"stem": [line], "question_type": "问答题", "answer": [""]}
                current_key = "stem"
            elif "stem" in current:
                current.setdefault("stem", []).append(line)

    if current and "stem" in current:
        questions.append(_normalize_parsed_item(current))

    return questions


def _normalize_parsed_item(item: dict[str, list[str]]) -> dict[str, Any]:
    """Convert parsed field lists into a single question dict."""
    result: dict[str, Any] = {}
    for key, lines in item.items():
        text = "\n".join(lines)
        if key == "options":
            # Parse options: "A. xxx B. xxx" or list lines
            if any(line.startswith(t) for t in "ABCDEFGHIJ") or any(line.startswith(f"{t}.") for t in "ABCDEFGHIJ"):
                import re as _re
                options = _re.split(r"\s+[A-Z][.、）)]\s*|\s+", text)
                result[key] = [o.strip() for o in options if o.strip() and not _re.match(r"^[A-Z][.、）)]?$", o.strip())]
            else:
                result[key] = [line.strip() for line in lines]
        elif key in ("stem", "content", "material", "explanation"):
            result[key] = text
        else:
            result[key] = text
    if "options" not in result:
        result["options"] = []
    return result


@app.get("/api/v1/import/template")
def get_import_template(
    type: str = Query(..., description="题目类型: xingce/shenlun/interview/professional/politics"),
    format: str = Query("json", description="模板格式: json/excel"),
) -> dict[str, Any]:
    """获取题目导入模板，返回字段说明和示例数据。"""
    table_map = {
        "xingce": "xingce_questions",
        "shenlun": "shenlun_questions",
        "interview": "interview_questions",
        "professional": "professional_subject_questions",
        "politics": "politics_hotspots",
    }
    table_name = table_map.get(type)
    if not table_name:
        raise HTTPException(status_code=400, detail=f"不支持的题目类型: {type}，可选: {', '.join(table_map.keys())}")

    schema = QUESTION_TABLE_SCHEMA[table_name]

    # Build example data
    examples = {
        "xingce_questions": {
            "module": "言语理解",
            "sub_module": "选词填空",
            "question_type": "实词辨析",
            "stem": "在新时代的伟大实践中，我们党____了一系列重大理论创新成果。",
            "options": ["形成", "创造", "提炼", "凝练"],
            "answer": "A",
            "explanation": "'形成'与'理论创新成果'搭配恰当。",
            "difficulty": "中等",
            "source": "2024国考行测真题",
        },
        "shenlun_questions": {
            "question_type": "归纳概括题",
            "material": "给定材料内容...",
            "requirement": "请概括材料反映的主要问题，不超过200字。",
            "word_limit": 200,
            "reference_answer": "参考答案内容...",
            "scoring_points": ["要点1", "要点2"],
            "source": "2024国考申论真题",
        },
        "interview_questions": {
            "question_type": "综合分析题",
            "title": "基层减负",
            "content": "有人说基层工作千头万绪，减负就是少开会、少填表。对此你怎么看？",
            "reference_points": "表明态度；分析基层负担来源；提出对策。",
            "difficulty": "中等",
            "source": "2024省考面试真题",
        },
        "professional_subject_questions": {
            "subject": "行政执法",
            "knowledge_point": "行政处罚程序",
            "stem": "行政机关作出行政处罚决定前，应当依法履行哪项程序？",
            "options": ["告知程序", "任意程序", "备案程序", "内部审批即可"],
            "answer": "告知程序",
            "explanation": "行政处罚前应告知当事人拟处罚内容及陈述申辩权。",
            "difficulty": "基础",
            "source": "专业科目真题",
        },
        "politics_hotspots": {
            "title": "新质生产力",
            "category": "高质量发展",
            "plain_explanation": "用科技创新推动产业升级。",
            "policy_background": "高质量发展要求加快形成新的增长动能。",
            "shenlun_angles": "科技创新、产业升级、人才支撑。",
            "interview_angles": "从创新、实体经济和青年责任展开。",
            "golden_sentences": "向新而行，以质致远。",
            "source": "政策学习整理",
        },
    }

    return ok({
        "table": table_name,
        "requiredFields": schema["required"],
        "optionalFields": list(set(examples[table_name].keys()) - set(schema["required"])),
        "jsonFields": schema["json_columns"],
        "defaults": schema["defaults"],
        "example": examples[table_name],
    })


@app.post("/api/v1/import/questions")
async def import_questions(
    type: str = Query(..., description="题目类型: xingce/shenlun/interview/professional/politics"),
    file: UploadFile = File(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """
    批量导入题目，支持 JSON 和 Excel (.xlsx) 格式。

    - JSON: 数组格式，每个元素是一道题目
    - Excel: 第一行为表头（支持中英文表头），后续为数据行
    """
    user_id = current_user_id(current_user)

    table_map = {
        "xingce": "xingce_questions",
        "shenlun": "shenlun_questions",
        "interview": "interview_questions",
        "professional": "professional_subject_questions",
        "politics": "politics_hotspots",
    }
    table_name = table_map.get(type)
    if not table_name:
        raise HTTPException(status_code=400, detail=f"不支持的题目类型: {type}")

    # Read file content
    content_bytes = await file.read()
    filename = file.filename or ""

    try:
        if filename.endswith(".xlsx") or filename.endswith(".xls"):
            questions = _parse_excel_questions(content_bytes)
        elif filename.endswith(".json"):
            questions = _parse_json_questions(content_bytes.decode("utf-8"))
        elif filename.endswith(".docx"):
            questions = _parse_docx_questions(content_bytes)
        elif filename.endswith(".pdf"):
            questions = _parse_pdf_questions(content_bytes)
        else:
            # Try JSON first, then Excel, then Word, then PDF
            try:
                questions = _parse_json_questions(content_bytes.decode("utf-8"))
            except (_json.JSONDecodeError, UnicodeDecodeError):
                try:
                    questions = _parse_excel_questions(content_bytes)
                except Exception:
                    try:
                        questions = _parse_docx_questions(content_bytes)
                    except Exception:
                        try:
                            questions = _parse_pdf_questions(content_bytes)
                        except Exception:
                            raise HTTPException(status_code=400, detail="无法识别文件格式，请上传 JSON (.json)、Excel (.xlsx)、Word (.docx) 或 PDF (.pdf) 文件")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"文件解析失败: {str(e)}")

    if not questions:
        raise HTTPException(status_code=400, detail="文件中没有有效的题目数据")

    # Import questions
    schema = QUESTION_TABLE_SCHEMA[table_name]
    imported = 0
    skipped = 0
    errors_detail: list[str] = []

    with get_connection() as conn:
        for i, row in enumerate(questions):
            values, row_errors = _normalize_row_for_insert(table_name, row, user_id)
            if row_errors:
                skipped += 1
                errors_detail.append(f"第 {i + 1} 条: {'; '.join(row_errors)}")
                continue

            try:
                conn.execute(schema["insert_sql"], values)
                imported += 1
            except Exception as e:
                skipped += 1
                errors_detail.append(f"第 {i + 1} 条: 导入失败 - {str(e)}")

    return ok({
        "imported": imported,
        "skipped": skipped,
        "total": len(questions),
        "errors": errors_detail[:20],  # Only show first 20 errors
    })


@app.post("/api/v1/import/questions/json")
async def import_questions_json(
    payload: dict[str, Any] = Body(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """
    直接通过 JSON 请求体导入题目。

    请求体格式:
    {
        "type": "xingce",  // xingce/shenlun/interview/professional/politics
        "questions": [...]  // 题目数组
    }
    """
    user_id = current_user_id(current_user)

    q_type = payload.get("type")
    questions = payload.get("questions") or []

    table_map = {
        "xingce": "xingce_questions",
        "shenlun": "shenlun_questions",
        "interview": "interview_questions",
        "professional": "professional_subject_questions",
        "politics": "politics_hotspots",
    }
    table_name = table_map.get(q_type)
    if not table_name:
        raise HTTPException(status_code=400, detail=f"不支持的题目类型: {q_type}，可选: {', '.join(table_map.keys())}")

    if not questions:
        raise HTTPException(status_code=400, detail="题目列表不能为空")

    schema = QUESTION_TABLE_SCHEMA[table_name]
    imported = 0
    skipped = 0
    errors_detail: list[str] = []

    with get_connection() as conn:
        for i, row in enumerate(questions):
            values, row_errors = _normalize_row_for_insert(table_name, row, user_id)
            if row_errors:
                skipped += 1
                errors_detail.append(f"第 {i + 1} 条: {'; '.join(row_errors)}")
                continue

            try:
                conn.execute(schema["insert_sql"], values)
                imported += 1
            except Exception as e:
                skipped += 1
                errors_detail.append(f"第 {i + 1} 条: 导入失败 - {str(e)}")

    return ok({
        "imported": imported,
        "skipped": skipped,
        "total": len(questions),
        "errors": errors_detail[:20],
    })
