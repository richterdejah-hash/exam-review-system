from __future__ import annotations

import json
import os
import re
import time
from typing import Any

import httpx

from .database import encode_json, get_connection, now_text


DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")


def extract_json_object(text: str) -> dict[str, Any] | None:
    """从模型回复中提取第一个 JSON 对象，兼容 Markdown 代码块和前后解释文字。"""

    if not text:
        return None

    candidates = [text.strip()]
    candidates.extend(re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL | re.IGNORECASE))

    start = text.find("{")
    while start != -1:
        depth = 0
        in_string = False
        escaped = False
        for index in range(start, len(text)):
            char = text[index]
            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
                continue
            if char == '"':
                in_string = True
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    candidates.append(text[start : index + 1])
                    break
        start = text.find("{", start + 1)

    for candidate in candidates:
        try:
            payload = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            return payload
    return None


def _log_ai_call(
    scene: str,
    prompt: str,
    response: str,
    success: bool,
    error_message: str | None,
    latency_ms: int,
    user_id: int | None = None,
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO ai_call_logs (
                user_id, scene, model_name, prompt_summary, request_payload, response_payload,
                success, error_message, latency_ms, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                scene,
                DEEPSEEK_MODEL,
                prompt[:300],
                encode_json({"prompt": prompt[:2000]}),
                response[:4000],
                1 if success else 0,
                error_message,
                latency_ms,
                now_text(),
            ),
        )


async def call_deepseek(scene: str, prompt: str, user_id: int | None = None) -> str:
    """调用 DeepSeek；没有密钥或调用失败时返回本地可用建议，保证自用流程不断掉。"""

    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key or api_key == "your_deepseek_api_key":
        response = local_ai_reply(scene, prompt)
        _log_ai_call(scene, prompt, response, False, "未配置 DEEPSEEK_API_KEY，已使用本地规则建议。", 0, user_id)
        return response

    started = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            result = await client.post(
                f"{DEEPSEEK_BASE_URL.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": DEEPSEEK_MODEL,
                    "messages": [
                        {
                            "role": "system",
                            "content": "你是严谨的公考学习教练，回答要具体、可执行、适合中国公务员考试备考。",
                        },
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.4,
                },
            )
            result.raise_for_status()
            payload = result.json()
            content = payload["choices"][0]["message"]["content"]
            latency_ms = int((time.perf_counter() - started) * 1000)
            _log_ai_call(scene, prompt, content, True, None, latency_ms, user_id)
            return content
    except Exception as exc:  # noqa: BLE001
        latency_ms = int((time.perf_counter() - started) * 1000)
        response = local_ai_reply(scene, prompt)
        _log_ai_call(scene, prompt, response, False, str(exc), latency_ms, user_id)
        return response


async def call_deepseek_json(
    scene: str,
    prompt: str,
    fallback: dict[str, Any],
    user_id: int | None = None,
) -> dict[str, Any]:
    """要求 DeepSeek 返回 JSON；解析失败时返回稳定兜底结构，前端不会因格式漂移中断。"""

    json_prompt = (
        f"{prompt}\n\n"
        "请只返回一个 JSON 对象，不要使用 Markdown，不要添加解释文字。"
        "字段缺失时也要保留字段名并给出空数组、空字符串或合理建议。"
    )
    raw = await call_deepseek(scene, json_prompt, user_id=user_id)
    parsed = extract_json_object(raw)
    if parsed is None:
        result = dict(fallback)
        result["rawText"] = raw
        return result
    result = dict(fallback)
    result.update(parsed)
    result.setdefault("rawText", raw)
    return result


def local_ai_reply(scene: str, prompt: str) -> str:
    if "申论" in scene or "批改" in scene:
        return (
            "本地批改建议：答案需要先保证要点完整，再优化表达。建议按“问题表现-原因分析-对策建议”组织，"
            "避免只写宏观口号。预计得分区间可先按 18-22 分自评，重点检查是否漏掉群众参与、基层负担、"
            "数据共享和执行闭环等要点。"
        )
    if "面试" in scene:
        return (
            "本地面试建议：你的回答要先亮明态度，再分层分析，最后给出可执行措施。注意减少空话，"
            "增加群众视角、岗位职责和落地动作，例如建立台账、明确责任、跟踪反馈。"
        )
    if "行测" in scene or "图推" in prompt:
        return (
            "本地行测建议：图推先按构图、位置、数量、属性、叠加五类顺序排查。做错后不要只看答案，"
            "要记录第一眼判断方向、被哪个干扰项带偏、是否数错点线面。"
        )
    if "计划" in scene:
        return (
            "本地计划建议：今天优先完成图推专项 20 题、资料分析 10 题、申论素材 1 条和错题复盘 20 分钟。"
            "如果时间不足，优先保留错题复盘和薄弱模块训练。"
        )
    return (
        "本地 AI 教练建议：先抓住当前最影响提分的薄弱点，不要平均用力。今天建议完成一组限时训练、"
        "一次错题复盘和一条申论素材沉淀，晚上用 5 分钟写下明天调整项。"
    )


def _as_list(value: Any, fallback: list[str]) -> list[str]:
    if isinstance(value, list):
        return [str(item) for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        return [item.strip() for item in re.split(r"[、,，;\n]", value) if item.strip()]
    return fallback


def _first_value(payload: dict[str, Any], keys: list[str], fallback: str) -> str:
    for key in keys:
        value = payload.get(key)
        if value:
            return str(value)
    return fallback


def build_review_payload(raw_text: str | dict[str, Any]) -> dict[str, Any]:
    """将 AI 文本包装成前端稳定可用的批改结构。"""

    parsed = raw_text if isinstance(raw_text, dict) else extract_json_object(raw_text)
    payload = parsed if isinstance(parsed, dict) else {}
    raw_display = raw_text if isinstance(raw_text, str) else payload.get("optimizedAnswer") or payload.get("rawText") or ""

    return {
        "scoreRange": _first_value(payload, ["scoreRange", "score_range", "estimatedScore"], "18-22分"),
        "mainProblem": _first_value(payload, ["mainProblem", "main_problem", "problem"], "要点完整度和机关表达仍需加强。"),
        "missingPoints": _as_list(payload.get("missingPoints") or payload.get("missing_points"), ["群众参与不足", "基层执行压力", "数据共享不充分"]),
        "logicAdvice": _first_value(payload, ["logicAdvice", "logic_advice", "advice"], "建议按问题、原因、对策三层展开，并用序号增强条理。"),
        "optimizedAnswer": _first_value(payload, ["optimizedAnswer", "optimized_answer", "answer"], str(raw_display)),
    }


async def generate_interview_coach_advice(
    video_metrics: dict[str, Any] | None,
    text_score: float,
    video_score: float | None,
    user_id: int | None = None,
) -> str:
    """Generate personalized interview improvement advice based on video metrics."""

    if not video_metrics:
        return "暂无视频评分数据，建议开启摄像头进行面试练习，以获得更全面的表现评估。"

    # Build context about user's non-verbal performance
    context_parts = [
        f"文本评分：{text_score}分",
        f"非语言评分：{video_score}分" if video_score else "非语言评分：未采集",
    ]

    metrics_context = []
    if video_metrics.get("poseStability", 0) < 70:
        metrics_context.append("姿态稳定性偏低（{:.0f}%），存在频繁晃动或坐姿不端正的问题".format(video_metrics.get("poseStability", 0)))
    if video_metrics.get("eyeContact", 0) < 70:
        metrics_context.append("眼神交流不足（{:.0f}%），眼神偏离屏幕较多".format(video_metrics.get("eyeContact", 0)))
    if video_metrics.get("expression", 0) < 70:
        metrics_context.append("表情管理需改进（{:.0f}%），紧张感较明显".format(video_metrics.get("expression", 0)))
    if video_metrics.get("gesture", 0) < 70:
        metrics_context.append("手势配合不够自然（{:.0f}%），建议练习适度手势".format(video_metrics.get("gesture", 0)))

    prompt = (
        f"考生面试表现分析：\n"
        f"{chr(10).join(context_parts)}\n\n"
        f"非语言行为具体问题：\n"
        f"{chr(10).join(metrics_context) if metrics_context else '各项指标表现良好'}\n\n"
        f"请给出3-5条具体可执行的面试改进建议，重点关注非语言表达方面的提升。"
        f"回复要求简洁、针对性强，每条建议控制在20字以内。"
    )

    return await call_deepseek("面试教练", prompt, user_id=user_id)
