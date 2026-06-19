from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app.main import app
from backend.app.database import DEFAULT_USER_EMAIL, DEFAULT_USER_PASSWORD


def auth_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        json={"account": DEFAULT_USER_EMAIL, "password": DEFAULT_USER_PASSWORD},
    )
    if response.status_code != 200:
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "烟测用户",
                "email": DEFAULT_USER_EMAIL,
                "password": DEFAULT_USER_PASSWORD,
            },
        )
    payload = response.json()
    assert payload["code"] == 200
    token = payload["data"]["token"]
    assert token
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()["data"]["email"]
    return {"Authorization": f"Bearer {token}"}


def normal_user_headers(client: TestClient) -> dict[str, str]:
    email = "smoke-normal@example.com"
    password = "smoke123456"
    response = client.post(
        "/api/v1/auth/register",
        json={"username": "普通烟测用户", "email": email, "password": password},
    )
    if response.status_code != 200:
        response = client.post("/api/v1/auth/login", json={"account": email, "password": password})
    token = response.json()["data"]["token"]
    return {"Authorization": f"Bearer {token}"}


def main() -> None:
    with TestClient(app) as client:
        assert client.get("/api/v1/health").json()["code"] == 200
        headers = auth_headers(client)
        assert client.get("/api/v1/user/profile", headers=headers).json()["data"]["target_exam"]
        assert client.get("/api/v1/admin/users", headers=headers).json()["data"]["records"]
        assert client.get("/api/v1/admin/users", headers=normal_user_headers(client)).status_code == 403

        positions = client.get("/api/v1/positions?pageNum=1&pageSize=10", headers=headers).json()["data"]["records"]
        assert positions
        created_position = client.post(
            "/api/v1/positions",
            json={
                "examName": "烟测省考",
                "recruitUnit": "烟测单位",
                "positionName": "烟测岗位",
                "recruitCount": 1,
                "educationRequirement": "本科及以上",
                "majorRequirement": "不限",
            },
            headers=headers,
        ).json()["data"]
        assert created_position["id"]
        updated_position = client.put(
            f"/api/v1/positions/{created_position['id']}",
            json={"positionName": "烟测岗位-已更新"},
            headers=headers,
        ).json()["data"]
        assert updated_position["position_name"] == "烟测岗位-已更新"
        assert client.post(f"/api/v1/positions/{created_position['id']}/analyze", json={}, headers=headers).json()["code"] == 200
        assert client.delete(f"/api/v1/positions/{created_position['id']}", headers=headers).json()["data"] is True

        announcements = client.get("/api/v1/announcements?pageNum=1&pageSize=10", headers=headers).json()["data"]["records"]
        assert announcements
        reminders = client.get("/api/v1/announcements/reminders?futureDays=180", headers=headers).json()["data"]
        assert reminders["records"]

        xingce_questions = client.get("/api/v1/xingce/questions?pageNum=1&pageSize=10").json()["data"]["records"]
        assert xingce_questions
        assert client.post(
            "/api/v1/xingce/practice-records",
            json={
                "questionId": xingce_questions[0]["id"],
                "userAnswer": xingce_questions[0]["answer"],
                "timeSpentSeconds": 42,
                "practiceMode": "烟测",
            },
            headers=headers,
        ).json()["data"]["isCorrect"] is True

        shenlun_questions = client.get("/api/v1/shenlun/questions?pageNum=1&pageSize=10").json()["data"]["records"]
        assert shenlun_questions
        answer = client.post(
            "/api/v1/shenlun/answers",
            json={
                "questionId": shenlun_questions[0]["id"],
                "answerContent": "主要问题包括群众参与不足、基层重复填报、数据共享不充分和平台使用门槛较高。",
            },
            headers=headers,
        ).json()["data"]
        assert client.post(f"/api/v1/shenlun/answers/{answer['id']}/ai-review", json={}, headers=headers).json()["data"]["scoreRange"]

        material = client.post(
            "/api/v1/materials",
            json={
                "title": "烟测素材",
                "theme": "基层治理",
                "background": "烟测背景",
                "caseDetail": "烟测案例",
                "usefulExpressions": "烟测表达",
                "applicableQuestionTypes": ["大作文"],
            },
            headers=headers,
        ).json()["data"]
        assert material["applicable_question_types"] == ["大作文"]
        updated_material = client.put(
            f"/api/v1/materials/{material['id']}",
            json={"title": "烟测素材-已更新", "favorite": True},
            headers=headers,
        ).json()["data"]
        assert updated_material["title"] == "烟测素材-已更新"
        assert client.delete(f"/api/v1/materials/{material['id']}", headers=headers).json()["data"] is True

        professional_questions = client.get("/api/v1/professional/questions?pageNum=1&pageSize=10", headers=headers).json()["data"]["records"]
        assert professional_questions
        assert client.post(
            "/api/v1/professional/practice-records",
            json={
                "questionId": professional_questions[0]["id"],
                "userAnswer": professional_questions[0]["answer"],
                "timeSpentSeconds": 35,
            },
            headers=headers,
        ).json()["data"]["isCorrect"] is True
        assert client.get("/api/v1/professional/notes?pageNum=1&pageSize=10", headers=headers).json()["data"]["records"]

        review = client.post(
            "/api/v1/study-reviews",
            json={
                "reviewDate": "2026-06-11",
                "reviewType": "每日",
                "completedTasks": "烟测任务",
                "problems": "烟测问题",
                "adjustments": "烟测调整",
                "nextFocus": "继续完善闭环",
            },
            headers=headers,
        ).json()["data"]
        assert review["id"]
        assert client.get("/api/v1/study-reviews/weekly", headers=headers).json()["data"]["records"]

        today_plan = client.get("/api/v1/study-plans/today", headers=headers).json()["data"]
        toggled_tasks = [{**task, "done": True} for task in today_plan["tasks"]]
        updated_plan = client.patch(
            f"/api/v1/study-plans/{today_plan['id']}/status",
            json={"completionStatus": "已完成", "tasks": toggled_tasks},
            headers=headers,
        ).json()["data"]
        assert updated_plan["completion_status"] == "已完成"
        assert all(task["done"] for task in updated_plan["tasks"])

        mock = client.post(
            "/api/v1/mock-exams",
            json={"examName": "烟测模考", "examType": "行测+申论", "xingceEstimatedScore": 70},
            headers=headers,
        ).json()["data"]
        report = client.get(f"/api/v1/mock-exams/{mock['id']}/report", headers=headers).json()["data"]
        assert report["moduleAccuracy"]

        interview_questions = client.get("/api/v1/interview/questions?pageNum=1&pageSize=10", headers=headers).json()["data"]["records"]
        assert interview_questions
        interview_record = client.post(
            "/api/v1/interview/practice-records",
            json={
                "questionId": interview_questions[0]["id"],
                "answerText": "烟测面试作答，先表态，再分析原因，最后提出措施。",
                "durationSeconds": 180,
            },
            headers=headers,
        ).json()["data"]
        assert interview_record["id"]
        assert client.get("/api/v1/interview/practice-records?pageNum=1&pageSize=10", headers=headers).json()["data"]["records"]

        assert client.post(
            "/api/v1/ai-coach/chat",
            json={"scene": "学习教练", "message": "今天怎么练图推？"},
            headers=headers,
        ).json()["data"]["reply"]
        backup = client.get("/api/v1/system/export", headers=headers).json()["data"]
        assert backup["user"]["email"]
        assert backup["tables"]["user_profiles"]

    print("backend-smoke-ok")


if __name__ == "__main__":
    main()
