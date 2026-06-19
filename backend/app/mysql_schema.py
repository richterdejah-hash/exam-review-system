"""MySQL 原生建表语句。

运行时数据库以 MySQL 为准；SQLite 只作为旧数据迁移来源。
"""

MYSQL_TABLES = [
    "users",
    "auth_sessions",
    "user_profiles",
    "positions",
    "announcements",
    "xingce_questions",
    "xingce_practice_records",
    "xingce_error_reviews",
    "shenlun_questions",
    "shenlun_answers",
    "materials",
    "politics_hotspots",
    "mock_exams",
    "interview_questions",
    "interview_practice_records",
    "interview_videos",
    "professional_subject_questions",
    "professional_practice_records",
    "professional_notes",
    "study_plans",
    "study_reviews",
    "knowledge_items",
    "knowledge_tags",
    "knowledge_item_tags",
    "ai_call_logs",
]

MYSQL_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(100) NOT NULL,
    email VARCHAR(191) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(30) NOT NULL DEFAULT 'user',
    is_active TINYINT NOT NULL DEFAULT 1,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS auth_sessions (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    token_hash CHAR(64) NOT NULL UNIQUE,
    expires_at VARCHAR(32) NOT NULL,
    created_at VARCHAR(32) NOT NULL,
    last_used_at VARCHAR(32) NOT NULL,
    INDEX idx_auth_sessions_user_id (user_id),
    INDEX idx_auth_sessions_expires_at (expires_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS user_profiles (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL DEFAULT 1,
    target_exam VARCHAR(100) NOT NULL,
    target_region VARCHAR(100) NOT NULL,
    target_position_direction VARCHAR(255) NOT NULL,
    current_stage VARCHAR(100) NOT NULL,
    daily_study_minutes INT NOT NULL,
    current_xingce_level TEXT NOT NULL,
    current_shenlun_level TEXT NOT NULL,
    need_professional_subject TINYINT NOT NULL DEFAULT 0,
    entered_interview TINYINT NOT NULL DEFAULT 0,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_user_profiles_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS positions (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL DEFAULT 1,
    exam_name VARCHAR(191) NOT NULL,
    recruit_unit VARCHAR(255) NOT NULL,
    position_name VARCHAR(255) NOT NULL,
    recruit_count INT NOT NULL,
    education_requirement VARCHAR(255) NOT NULL,
    major_requirement VARCHAR(255) NOT NULL,
    political_requirement VARCHAR(255) NOT NULL,
    grassroots_requirement VARCHAR(255) NOT NULL,
    fresh_graduate_only TINYINT NOT NULL DEFAULT 0,
    need_professional_subject TINYINT NOT NULL DEFAULT 0,
    previous_interview_score DOUBLE,
    previous_competition_ratio VARCHAR(100),
    match_result VARCHAR(255),
    match_reason TEXT,
    announcement_date VARCHAR(32),
    registration_end VARCHAR(32),
    written_exam_date VARCHAR(32),
    deleted TINYINT NOT NULL DEFAULT 0,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_positions_user_deleted (user_id, deleted),
    INDEX idx_positions_exam_name (exam_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS announcements (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL DEFAULT 1,
    exam_name VARCHAR(191) NOT NULL,
    announcement_url TEXT,
    announcement_date VARCHAR(32),
    registration_start VARCHAR(32),
    registration_end VARCHAR(32),
    payment_deadline VARCHAR(32),
    admission_ticket_date VARCHAR(32),
    written_exam_date VARCHAR(32),
    score_release_date VARCHAR(32),
    interview_date VARCHAR(32),
    reminder_enabled TINYINT NOT NULL DEFAULT 1,
    deleted TINYINT NOT NULL DEFAULT 0,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_announcements_user_deleted (user_id, deleted),
    INDEX idx_announcements_written_exam_date (written_exam_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS xingce_questions (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    module VARCHAR(100) NOT NULL,
    sub_module VARCHAR(100) NOT NULL,
    question_type VARCHAR(100) NOT NULL,
    stem TEXT NOT NULL,
    options TEXT NOT NULL,
    answer TEXT NOT NULL,
    explanation TEXT NOT NULL,
    difficulty VARCHAR(50) NOT NULL,
    source VARCHAR(255),
    deleted TINYINT NOT NULL DEFAULT 0,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_xingce_questions_module (module, sub_module, deleted)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS xingce_practice_records (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL DEFAULT 1,
    question_id BIGINT NOT NULL,
    user_answer TEXT NOT NULL,
    is_correct TINYINT NOT NULL,
    time_spent_seconds INT NOT NULL,
    practice_mode VARCHAR(100) NOT NULL,
    module VARCHAR(100),
    sub_module VARCHAR(100),
    practiced_at VARCHAR(32) NOT NULL,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_xingce_records_user_question (user_id, question_id),
    INDEX idx_xingce_records_user_practiced (user_id, practiced_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS xingce_error_reviews (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL DEFAULT 1,
    question_id BIGINT NOT NULL,
    error_reason VARCHAR(255) NOT NULL,
    error_detail TEXT,
    ai_explanation TEXT,
    review_status VARCHAR(50) NOT NULL DEFAULT '待复盘',
    next_review_date VARCHAR(32),
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_xingce_errors_user_status (user_id, review_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS shenlun_questions (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    question_type VARCHAR(100) NOT NULL,
    material TEXT NOT NULL,
    requirement TEXT NOT NULL,
    word_limit INT NOT NULL,
    reference_answer TEXT,
    scoring_points TEXT,
    source VARCHAR(255),
    deleted TINYINT NOT NULL DEFAULT 0,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_shenlun_questions_type (question_type, deleted)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS shenlun_answers (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL DEFAULT 1,
    question_id BIGINT NOT NULL,
    answer_content TEXT NOT NULL,
    word_count INT NOT NULL,
    submitted_at VARCHAR(32) NOT NULL,
    ai_review TEXT,
    score_range VARCHAR(100),
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_shenlun_answers_user (user_id),
    INDEX idx_shenlun_answers_user_submitted (user_id, submitted_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS materials (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL DEFAULT 1,
    title VARCHAR(255) NOT NULL,
    theme VARCHAR(100) NOT NULL,
    background TEXT,
    case_detail TEXT,
    useful_expressions TEXT,
    applicable_question_types TEXT,
    essay_angles TEXT,
    source VARCHAR(255),
    favorite TINYINT NOT NULL DEFAULT 0,
    deleted TINYINT NOT NULL DEFAULT 0,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_materials_user_theme (user_id, theme, deleted)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS politics_hotspots (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    plain_explanation TEXT,
    policy_background TEXT,
    shenlun_angles TEXT,
    interview_angles TEXT,
    essay_points TEXT,
    golden_sentences TEXT,
    possible_exam_methods TEXT,
    source VARCHAR(255),
    published_at VARCHAR(32),
    deleted TINYINT NOT NULL DEFAULT 0,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_politics_hotspots_category (category, deleted)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS mock_exams (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL DEFAULT 1,
    exam_type VARCHAR(100) NOT NULL,
    exam_name VARCHAR(255) NOT NULL,
    xingce_estimated_score DOUBLE,
    shenlun_score_range VARCHAR(100),
    total_estimated_score DOUBLE,
    module_accuracy TEXT,
    module_time_usage TEXT,
    error_type_distribution TEXT,
    next_suggestion TEXT,
    started_at VARCHAR(32),
    finished_at VARCHAR(32),
    deleted TINYINT NOT NULL DEFAULT 0,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_mock_exams_user_deleted (user_id, deleted)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS interview_questions (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    question_type VARCHAR(100) NOT NULL,
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    reference_points TEXT,
    difficulty VARCHAR(50) NOT NULL,
    source VARCHAR(255),
    deleted TINYINT NOT NULL DEFAULT 0,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_interview_questions_type (question_type, deleted)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS interview_practice_records (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL DEFAULT 1,
    question_id BIGINT NOT NULL,
    answer_text TEXT NOT NULL,
    duration_seconds INT NOT NULL,
    ai_review TEXT,
    score_range VARCHAR(100),
    video_metrics TEXT,
    video_score_range VARCHAR(100),
    has_video TINYINT NOT NULL DEFAULT 0,
    speech_metrics TEXT,
    speech_score_range VARCHAR(100),
    has_speech TINYINT NOT NULL DEFAULT 0,
    practiced_at VARCHAR(32) NOT NULL,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_interview_records_user (user_id),
    INDEX idx_interview_records_user_practiced (user_id, practiced_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS interview_videos (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    record_id BIGINT NOT NULL,
    video_path TEXT NOT NULL,
    duration_seconds INT,
    key_moments TEXT,
    created_at VARCHAR(32) NOT NULL,
    INDEX idx_interview_videos_record_id (record_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS professional_subject_questions (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL DEFAULT 0,
    subject VARCHAR(100) NOT NULL,
    knowledge_point VARCHAR(255) NOT NULL,
    stem TEXT NOT NULL,
    options TEXT NOT NULL,
    answer TEXT NOT NULL,
    explanation TEXT NOT NULL,
    difficulty VARCHAR(50) NOT NULL,
    source VARCHAR(255),
    deleted TINYINT NOT NULL DEFAULT 0,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_professional_questions_user_subject (user_id, subject, deleted)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS professional_practice_records (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL DEFAULT 1,
    question_id BIGINT NOT NULL,
    subject VARCHAR(100) NOT NULL,
    knowledge_point VARCHAR(255) NOT NULL,
    user_answer TEXT NOT NULL,
    is_correct TINYINT NOT NULL,
    time_spent_seconds INT NOT NULL,
    practiced_at VARCHAR(32) NOT NULL,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_professional_records_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS professional_notes (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL DEFAULT 1,
    subject VARCHAR(100) NOT NULL,
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    source VARCHAR(255),
    favorite TINYINT NOT NULL DEFAULT 0,
    deleted TINYINT NOT NULL DEFAULT 0,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_professional_notes_user_subject (user_id, subject, deleted)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS study_plans (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL DEFAULT 1,
    plan_date VARCHAR(32) NOT NULL,
    plan_type VARCHAR(50) NOT NULL,
    tasks TEXT NOT NULL,
    ai_suggestion TEXT,
    completion_status VARCHAR(50) NOT NULL DEFAULT '进行中',
    deleted TINYINT NOT NULL DEFAULT 0,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_study_plans_user_date (user_id, plan_date, deleted)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS study_reviews (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL DEFAULT 1,
    review_date VARCHAR(32) NOT NULL,
    review_type VARCHAR(50) NOT NULL,
    completed_tasks TEXT,
    problems TEXT,
    adjustments TEXT,
    next_focus TEXT,
    ai_summary TEXT,
    deleted TINYINT NOT NULL DEFAULT 0,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_study_reviews_user_date (user_id, review_date, deleted)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS knowledge_items (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    module VARCHAR(100),
    content MEDIUMTEXT NOT NULL,
    source_path VARCHAR(500),
    attachment_path VARCHAR(500),
    content_type VARCHAR(50) NOT NULL DEFAULT 'markdown',
    tags TEXT,
    content_hash VARCHAR(191) UNIQUE,
    parent_id BIGINT,
    level INT DEFAULT 0,
    source_type VARCHAR(80) DEFAULT 'manual',
    difficulty VARCHAR(50),
    exam_frequency VARCHAR(50),
    deleted TINYINT NOT NULL DEFAULT 0,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    INDEX idx_knowledge_category (category),
    INDEX idx_knowledge_module (module),
    INDEX idx_knowledge_parent (parent_id),
    INDEX idx_knowledge_source (source_path),
    INDEX idx_knowledge_items_hash (content_hash),
    INDEX idx_knowledge_items_deleted (deleted)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS knowledge_tags (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(191) UNIQUE NOT NULL,
    category VARCHAR(100),
    usage_count INT DEFAULT 0,
    created_at VARCHAR(32) NOT NULL,
    INDEX idx_tag_usage (usage_count)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS knowledge_item_tags (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    item_id BIGINT NOT NULL,
    tag_id BIGINT NOT NULL,
    created_at VARCHAR(32) NOT NULL,
    UNIQUE KEY uk_knowledge_item_tag (item_id, tag_id),
    INDEX idx_knowledge_item_tags_item (item_id),
    INDEX idx_knowledge_item_tags_tag (tag_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS ai_call_logs (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT,
    scene VARCHAR(100) NOT NULL,
    model_name VARCHAR(100),
    prompt_summary TEXT,
    request_payload TEXT,
    response_payload TEXT,
    success TINYINT NOT NULL,
    error_message TEXT,
    latency_ms INT,
    created_at VARCHAR(32) NOT NULL,
    INDEX idx_ai_call_logs_user_created (user_id, created_at),
    INDEX idx_ai_call_logs_scene (scene)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
"""
