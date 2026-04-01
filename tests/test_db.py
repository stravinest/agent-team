'''
SQLite DB 레이어 테스트
- 테이블 생성 확인
- 중복 초기화 안전성 확인
'''
import sqlite3
import os
import pytest

from db import init_db, get_connection, DB_PATH


@pytest.fixture(autouse=True)
def clean_db():
    '''테스트 전후로 DB 파일을 정리하는 픽스처'''
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    yield
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)


def _get_table_names(conn: sqlite3.Connection) -> list[str]:
    '''DB에 존재하는 테이블 이름 목록을 반환한다'''
    cursor = conn.execute(
        'SELECT name FROM sqlite_master WHERE type=\'table\' ORDER BY name'
    )
    return [row['name'] for row in cursor.fetchall()]


def test_agents_테이블이_생성된다():
    '''init_db 호출 후 agents 테이블이 존재하는지 확인한다'''
    init_db()
    conn = get_connection()
    tables = _get_table_names(conn)
    assert 'agents' in tables

    # 컬럼 구조도 확인한다
    cursor = conn.execute('PRAGMA table_info(agents)')
    columns = {row['name'] for row in cursor.fetchall()}
    expected = {'id', 'role', 'team_id', 'status', 'auto_poll', 'poll_interval', 'registered_at'}
    assert expected == columns
    conn.close()


def test_messages_테이블이_생성된다():
    '''init_db 호출 후 messages 테이블이 존재하는지 확인한다'''
    init_db()
    conn = get_connection()
    tables = _get_table_names(conn)
    assert 'messages' in tables

    cursor = conn.execute('PRAGMA table_info(messages)')
    columns = {row['name'] for row in cursor.fetchall()}
    expected = {'id', 'from_id', 'to_id', 'content', 'type', 'read', 'created_at'}
    assert expected == columns
    conn.close()


def test_tasks_테이블이_생성된다():
    '''init_db 호출 후 tasks 테이블이 존재하는지 확인한다'''
    init_db()
    conn = get_connection()
    tables = _get_table_names(conn)
    assert 'tasks' in tables

    cursor = conn.execute('PRAGMA table_info(tasks)')
    columns = {row['name'] for row in cursor.fetchall()}
    expected = {
        'id', 'team_id', 'title', 'description', 'assignee',
        'status', 'scope', 'result', 'created_by', 'created_at', 'updated_at'
    }
    assert expected == columns
    conn.close()


def test_workflow_state_테이블이_생성된다():
    '''init_db 호출 후 workflow_state 테이블이 존재하는지 확인한다'''
    init_db()
    conn = get_connection()
    tables = _get_table_names(conn)
    assert 'workflow_state' in tables

    cursor = conn.execute('PRAGMA table_info(workflow_state)')
    columns = {row['name'] for row in cursor.fetchall()}
    expected = {'id', 'team_id', 'skill_name', 'step', 'status', 'metadata', 'updated_at'}
    assert expected == columns
    conn.close()


def test_중복_초기화해도_에러가_발생하지_않는다():
    '''init_db를 여러 번 호출해도 예외가 발생하지 않아야 한다'''
    init_db()
    init_db()
    init_db()

    conn = get_connection()
    tables = _get_table_names(conn)
    assert 'agents' in tables
    assert 'messages' in tables
    assert 'tasks' in tables
    assert 'workflow_state' in tables
    conn.close()
