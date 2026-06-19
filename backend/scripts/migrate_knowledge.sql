-- 数据库迁移SQL - 知识库功能增强
-- 版本: 20260616_knowledge_enhancement
-- 创建时间: 2026-06-16

-- ============================================
-- 1. 扩展 knowledge_items 表
-- ============================================

-- 添加层级关系字段
ALTER TABLE knowledge_items ADD COLUMN parent_id INTEGER REFERENCES knowledge_items(id);
ALTER TABLE knowledge_items ADD COLUMN level INTEGER DEFAULT 0;
ALTER TABLE knowledge_items ADD COLUMN path TEXT;

-- 添加关联关系字段
ALTER TABLE knowledge_items ADD COLUMN related_ids TEXT;

-- 添加统计字段
ALTER TABLE knowledge_items ADD COLUMN question_count INTEGER DEFAULT 0;

-- 添加难度和频率字段
ALTER TABLE knowledge_items ADD COLUMN difficulty TEXT CHECK(difficulty IN ('简单', '中等', '困难'));
ALTER TABLE knowledge_items ADD COLUMN exam_frequency TEXT CHECK(exam_frequency IN ('高频', '中频', '低频'));

-- 添加AI增强字段
ALTER TABLE knowledge_items ADD COLUMN ai_summary TEXT;

-- 添加来源类型字段
ALTER TABLE knowledge_items ADD COLUMN source_type TEXT DEFAULT 'markdown';

-- ============================================
-- 2. 创建知识点关系表
-- ============================================

CREATE TABLE IF NOT EXISTS knowledge_relations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL REFERENCES knowledge_items(id) ON DELETE CASCADE,
    target_id INTEGER NOT NULL REFERENCES knowledge_items(id) ON DELETE CASCADE,
    relation_type TEXT NOT NULL DEFAULT 'related',
    weight REAL DEFAULT 1.0,
    description TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(source_id, target_id, relation_type)
);

-- ============================================
-- 3. 创建知识点标签表
-- ============================================

CREATE TABLE IF NOT EXISTS knowledge_tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    category TEXT,
    usage_count INTEGER DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ============================================
-- 4. 创建知识点与标签关联表
-- ============================================

CREATE TABLE IF NOT EXISTS knowledge_item_tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL REFERENCES knowledge_items(id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES knowledge_tags(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(item_id, tag_id)
);

-- ============================================
-- 5. 创建知识点与题目关联表
-- ============================================

CREATE TABLE IF NOT EXISTS knowledge_question_links (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    knowledge_id INTEGER NOT NULL REFERENCES knowledge_items(id) ON DELETE CASCADE,
    question_type TEXT NOT NULL,
    question_id INTEGER NOT NULL,
    relevance_score REAL DEFAULT 1.0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(knowledge_id, question_type, question_id)
);

-- ============================================
-- 6. 创建迁移版本记录表
-- ============================================

CREATE TABLE IF NOT EXISTS schema_migrations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    version TEXT NOT NULL UNIQUE,
    description TEXT,
    applied_at TEXT NOT NULL
);

-- ============================================
-- 7. 创建索引
-- ============================================

-- knowledge_items 表索引
CREATE INDEX IF NOT EXISTS idx_knowledge_parent ON knowledge_items(parent_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_level ON knowledge_items(level);
CREATE INDEX IF NOT EXISTS idx_knowledge_path ON knowledge_items(path);
CREATE INDEX IF NOT EXISTS idx_knowledge_category_module ON knowledge_items(category, module);
CREATE INDEX IF NOT EXISTS idx_knowledge_difficulty ON knowledge_items(difficulty);
CREATE INDEX IF NOT EXISTS idx_knowledge_frequency ON knowledge_items(exam_frequency);

-- knowledge_relations 表索引
CREATE INDEX IF NOT EXISTS idx_knowledge_relations_source ON knowledge_relations(source_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_relations_target ON knowledge_relations(target_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_relations_type ON knowledge_relations(relation_type);

-- knowledge_tags 表索引
CREATE INDEX IF NOT EXISTS idx_knowledge_tags_name ON knowledge_tags(name);
CREATE INDEX IF NOT EXISTS idx_knowledge_tags_category ON knowledge_tags(category);

-- knowledge_item_tags 表索引
CREATE INDEX IF NOT EXISTS idx_knowledge_item_tags_item ON knowledge_item_tags(item_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_item_tags_tag ON knowledge_item_tags(tag_id);

-- knowledge_question_links 表索引
CREATE INDEX IF NOT EXISTS idx_knowledge_question_links_knowledge ON knowledge_question_links(knowledge_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_question_links_question ON knowledge_question_links(question_type, question_id);

-- ============================================
-- 8. 记录迁移版本
-- ============================================

INSERT INTO schema_migrations (version, description, applied_at)
VALUES ('20260616_knowledge_enhancement', '扩展知识库功能:添加层级关系、标签系统、题目关联', datetime('now'));
