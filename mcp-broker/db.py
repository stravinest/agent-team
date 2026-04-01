'''
SQLite DB 레이어
- broker.db 파일 관리
- 테이블 초기화 (agents, messages, tasks, workflow_state)
'''
import sqlite3
import os

# DB 파일 경로: mcp-broker 디렉토리 내부
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'broker.db')


def get_connection() -> sqlite3.Connection:
    '''SQLite 연결을 반환한다 (WAL 모드, 외래키 활성화, Row 팩토리 설정)'''
    conn = sqlite3.connect(DB_PATH)
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA foreign_keys=ON')
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    '''4개 테이블을 생성한다 (이미 존재하면 무시)'''
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS agents (
            id TEXT PRIMARY KEY,
            role TEXT NOT NULL,
            team_id TEXT NOT NULL,
            status TEXT DEFAULT 'idle',
            auto_poll INTEGER DEFAULT 1,
            poll_interval INTEGER DEFAULT 5,
            registered_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_id TEXT NOT NULL,
            to_id TEXT NOT NULL,
            content TEXT NOT NULL,
            type TEXT DEFAULT 'chat',
            read INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            team_id TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            assignee TEXT,
            status TEXT DEFAULT 'pending',
            scope TEXT,
            result TEXT,
            created_by TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS workflow_state (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            team_id TEXT NOT NULL,
            skill_name TEXT,
            step TEXT,
            status TEXT DEFAULT 'active',
            metadata TEXT,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    conn.close()
