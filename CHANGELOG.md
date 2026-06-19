# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-06-17

### 🎉 Initial Release

First stable release of the **公考全流程智能复习系统** (Civil Service Exam Review System).

### ✨ Features

#### Core Modules
- **User Profile** - Exam target settings, level assessment, ability profile generation
- **Position Management** - Full CRUD, AI-powered position analysis (冲稳保)
- **Announcement Reminders** - Exam node CRUD, 30-day reminder alerts
- **Xingce Training** (行测) - Module-specific practice, error review, AI explanation
- **Shenlun Grading** (申论) - Answer submission, multi-dimensional AI grading
- **Material Library** - Material CRUD, favorite management
- **Politics Hotspots** - Hotspot CRUD, AI interpretation for essay/interview angles
- **Knowledge Base** - Category filtering, keyword search, item CRUD (admin)
- **Data Dashboard** - Learning trends, module stats, category distribution
- **Professional Subjects** - Custom questions, flashcards, AI explanation
- **Mock Exams** - Exam records, analysis reports, AI review
- **Interview Training** - Text + video scoring, radar chart visualization, AI coach advice
- **Study Reviews** - Daily/weekly review CRUD, weekly summary
- **AI Coach** - Free chat, daily advice, system data backup

#### AI Integration (10 Scenarios)
- AI Xingce Explanation (行测讲题)
- AI Shenlun Grading (申论批改)
- AI Hotspot Interpretation (时政热点解读)
- AI Mock Review (模考复盘)
- AI Interview Scoring (面试评分)
- AI Interview Coach Advice (面试教练建议)
- AI Coach Chat (AI教练对话)
- AI Today Advice (今日建议)
- AI Study Plan Generation (每日计划生成)
- AI Professional Explanation (专业科目讲解)

#### Interview Video Scoring
- MediaPipe frontend real-time detection (478 facial + 33 pose keypoints)
- WebSocket real-time metrics transmission
- Pose stability, eye contact, expression management scoring
- Text score (60%) + Video score (40%) fusion
- Radar chart visualization

#### Authentication & Security
- Token session authentication
- Password hashing (bcrypt)
- Multi-user data isolation
- Admin role separation

#### Deployment
- Docker Compose one-click deployment
- SQLite to MySQL migration script
- Nginx reverse proxy configuration

### 📊 Statistics

- 78 API endpoints
- 20 database tables
- 15 frontend pages
- ~8,000 lines of core code

### 🔧 Technical Stack

- Backend: Python 3.11 + FastAPI + SQLite/MySQL
- Frontend: React 19 + Vite + MediaPipe
- AI: DeepSeek API with local fallback
- Deployment: Docker Compose + Nginx

---

## Future Plans

See [development-plan.md](docs/development-plan.md) for roadmap.