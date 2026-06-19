@echo off
REM 数据库迁移批处理脚本
REM 用于在Windows环境下执行SQL迁移

setlocal

set DB_PATH=%~dp0..\data\exam_review.db
set SQL_FILE=%~dp0migrate_knowledge.sql
set BACKUP_DIR=%~dp0..\data\backups

echo ============================================
echo 数据库迁移脚本 - 知识库功能增强
echo ============================================
echo.

REM 检查数据库文件是否存在
if not exist "%DB_PATH%" (
    echo [错误] 数据库文件不存在: %DB_PATH%
    echo 请先运行主程序初始化数据库
    pause
    exit /b 1
)

REM 创建备份目录
if not exist "%BACKUP_DIR%" mkdir "%BACKUP_DIR%"

REM 备份数据库
set TIMESTAMP=%date:~0,4%%date:~5,2%%date:~8,2%_%time:~0,2%%time:~3,2%%time:~6,2%
set TIMESTAMP=%TIMESTAMP: =0%
set BACKUP_FILE=%BACKUP_DIR%\exam_review_backup_%TIMESTAMP%.db

echo [Step 1/3] 备份数据库...
copy "%DB_PATH%" "%BACKUP_FILE%" >nul
if %errorlevel% neq 0 (
    echo [错误] 备份失败
    pause
    exit /b 1
)
echo ✓ 数据库已备份到: %BACKUP_FILE%
echo.

REM 执行SQL迁移
echo [Step 2/3] 执行数据库迁移...
sqlite3 "%DB_PATH%" < "%SQL_FILE%"
if %errorlevel% neq 0 (
    echo [错误] 迁移失败
    echo 正在从备份恢复...
    copy "%BACKUP_FILE%" "%DB_PATH%" >nul
    echo 已从备份恢复
    pause
    exit /b 1
)
echo ✓ 数据库迁移成功
echo.

REM 验证迁移
echo [Step 3/3] 验证迁移结果...
sqlite3 "%DB_PATH%" "SELECT COUNT(*) as table_count FROM sqlite_master WHERE type='table' AND name IN ('knowledge_relations', 'knowledge_tags', 'knowledge_item_tags', 'knowledge_question_links', 'schema_migrations');"
echo.

echo ============================================
echo ✓ 迁移完成!
echo ============================================
echo.
echo 备份文件: %BACKUP_FILE%
echo.
pause
