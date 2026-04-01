'''
에이전트 관리 툴 테스트
- 에이전트 등록, 해제, 목록 조회 기능 검증
'''
import json
import os
import pytest

from db import init_db, get_connection, DB_PATH
from broker import register_agent, unregister_agent, list_agents


@pytest.fixture(autouse=True)
def clean_db():
    '''테스트 전후로 DB 파일을 정리하는 픽스처'''
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    init_db()
    yield
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)


def test_에이전트를_등록할_수_있다():
    '''register_agent 호출 시 등록 완료 메시지를 반환해야 한다'''
    result = register_agent('agent-1', 'planner', 'team-alpha')
    assert '등록 완료' in result
    assert 'agent-1' in result
    assert 'planner' in result
    assert 'team-alpha' in result


def test_등록된_에이전트가_DB에_저장된다():
    '''register_agent 호출 후 DB에서 해당 에이전트를 조회할 수 있어야 한다'''
    register_agent('agent-2', 'executor', 'team-beta')

    conn = get_connection()
    cursor = conn.execute('SELECT * FROM agents WHERE id = ?', ('agent-2',))
    row = cursor.fetchone()
    conn.close()

    assert row is not None
    assert row['id'] == 'agent-2'
    assert row['role'] == 'executor'
    assert row['team_id'] == 'team-beta'
    assert row['status'] == 'idle'


def test_같은_id로_재등록하면_역할이_업데이트된다():
    '''동일한 agent_id로 다시 등록하면 role과 team_id가 업데이트되어야 한다'''
    register_agent('agent-3', 'planner', 'team-alpha')
    register_agent('agent-3', 'executor', 'team-beta')

    conn = get_connection()
    cursor = conn.execute('SELECT * FROM agents WHERE id = ?', ('agent-3',))
    row = cursor.fetchone()
    conn.close()

    assert row['role'] == 'executor'
    assert row['team_id'] == 'team-beta'


def test_등록된_에이전트를_해제할_수_있다():
    '''등록된 에이전트를 unregister_agent로 해제하면 성공 메시지를 반환해야 한다'''
    register_agent('agent-4', 'debugger', 'team-gamma')
    result = unregister_agent('agent-4')
    assert '해제 완료' in result

    # DB에서도 삭제되었는지 확인한다
    conn = get_connection()
    cursor = conn.execute('SELECT * FROM agents WHERE id = ?', ('agent-4',))
    row = cursor.fetchone()
    conn.close()

    assert row is None


def test_존재하지_않는_에이전트를_해제하면_안내_메시지를_반환한다():
    '''존재하지 않는 에이전트를 해제 시도하면 안내 메시지를 반환해야 한다'''
    result = unregister_agent('nonexistent-agent')
    assert '존재하지 않는 에이전트' in result


def test_팀별_에이전트_목록을_조회할_수_있다():
    '''team_id를 지정하면 해당 팀의 에이전트만 반환해야 한다'''
    register_agent('a1', 'planner', 'team-x')
    register_agent('a2', 'executor', 'team-x')
    register_agent('a3', 'debugger', 'team-y')

    result = json.loads(list_agents(team_id='team-x'))
    assert len(result) == 2

    ids = {agent['id'] for agent in result}
    assert ids == {'a1', 'a2'}


def test_team_id_없이_전체_에이전트를_조회할_수_있다():
    '''team_id를 지정하지 않으면 전체 에이전트를 반환해야 한다'''
    register_agent('b1', 'planner', 'team-x')
    register_agent('b2', 'executor', 'team-y')
    register_agent('b3', 'debugger', 'team-z')

    result = json.loads(list_agents())
    assert len(result) == 3

    ids = {agent['id'] for agent in result}
    assert ids == {'b1', 'b2', 'b3'}
