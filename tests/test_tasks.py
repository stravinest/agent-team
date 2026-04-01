'''
태스크 관리 툴 테스트
- 태스크 생성, 수정, 내 태스크 조회, 목록 조회 기능 검증
'''
import json
import os
import pytest

from db import init_db, get_connection, DB_PATH
from broker import (
    register_agent,
    create_task,
    update_task,
    get_my_tasks,
    list_tasks,
)


@pytest.fixture(autouse=True)
def clean_db():
    '''테스트 전후로 DB 파일을 정리하는 픽스처'''
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    init_db()
    yield
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)


class TestCreateTask:
    '''create_task 함수 테스트'''

    def test_태스크를_생성할_수_있다(self):
        '''create_task 호출 시 생성된 태스크 정보를 JSON으로 반환해야 한다'''
        result = json.loads(create_task(
            team_id='team-a',
            title='API 설계',
            description='REST API 엔드포인트를 설계한다',
            assignee='agent-1',
            scope='backend',
            created_by='agent-leader',
        ))

        assert result['title'] == 'API 설계'
        assert result['assignee'] == 'agent-1'
        assert result['status'] == 'pending'
        assert result['scope'] == 'backend'
        assert 'id' in result

    def test_생성된_태스크가_DB에_저장된다(self):
        '''create_task 호출 후 DB에서 해당 태스크를 조회할 수 있어야 한다'''
        result = json.loads(create_task(
            team_id='team-a',
            title='DB 설계',
            description='스키마를 설계한다',
            assignee='agent-2',
            scope='database',
            created_by='agent-leader',
        ))

        conn = get_connection()
        cursor = conn.execute(
            'SELECT * FROM tasks WHERE id = ?',
            (result['id'],)
        )
        row = cursor.fetchone()
        conn.close()

        assert row is not None
        assert row['title'] == 'DB 설계'
        assert row['team_id'] == 'team-a'
        assert row['created_by'] == 'agent-leader'


class TestUpdateTask:
    '''update_task 함수 테스트'''

    def test_태스크_상태를_변경할_수_있다(self):
        '''update_task 호출 시 태스크 상태가 변경되어야 한다'''
        task = json.loads(create_task(
            team_id='team-a',
            title='테스트 태스크',
            description='테스트용',
            assignee='agent-1',
            scope='test',
            created_by='agent-leader',
        ))

        result = json.loads(update_task(task['id'], 'in_progress'))
        assert result['status'] == 'in_progress'

    def test_태스크_결과를_기록할_수_있다(self):
        '''update_task에 result를 전달하면 결과가 저장되어야 한다'''
        task = json.loads(create_task(
            team_id='team-a',
            title='결과 태스크',
            description='결과 기록 테스트',
            assignee='agent-1',
            scope='test',
            created_by='agent-leader',
        ))

        result = json.loads(update_task(task['id'], 'done', result='구현 완료'))
        assert result['status'] == 'done'
        assert result['result'] == '구현 완료'

    def test_존재하지_않는_태스크를_업데이트하면_에러_메시지를_반환한다(self):
        '''존재하지 않는 태스크 ID로 업데이트를 시도하면 에러 메시지를 반환해야 한다'''
        result = update_task(9999, 'done')
        assert '존재하지 않는 태스크' in result
        assert '9999' in result


class TestGetMyTasks:
    '''get_my_tasks 함수 테스트'''

    def test_내게_할당된_태스크를_조회할_수_있다(self):
        '''assignee가 본인인 태스크만 반환해야 한다'''
        create_task('team-a', '태스크 1', '설명 1', 'agent-1', 'scope-1', 'leader')
        create_task('team-a', '태스크 2', '설명 2', 'agent-1', 'scope-2', 'leader')
        create_task('team-a', '태스크 3', '설명 3', 'agent-2', 'scope-3', 'leader')

        result = json.loads(get_my_tasks('agent-1'))
        assert len(result) == 2

        titles = {task['title'] for task in result}
        assert titles == {'태스크 1', '태스크 2'}


class TestListTasks:
    '''list_tasks 함수 테스트'''

    def test_팀별_태스크를_조회할_수_있다(self):
        '''team_id를 지정하면 해당 팀의 태스크만 반환해야 한다'''
        create_task('team-a', '태스크 A1', '설명', 'agent-1', 'scope', 'leader')
        create_task('team-a', '태스크 A2', '설명', 'agent-2', 'scope', 'leader')
        create_task('team-b', '태스크 B1', '설명', 'agent-3', 'scope', 'leader')

        result = json.loads(list_tasks(team_id='team-a'))
        assert len(result) == 2

        titles = {task['title'] for task in result}
        assert titles == {'태스크 A1', '태스크 A2'}

    def test_상태별_태스크를_필터링할_수_있다(self):
        '''status를 지정하면 해당 상태의 태스크만 반환해야 한다'''
        task = json.loads(create_task(
            'team-a', '진행중 태스크', '설명', 'agent-1', 'scope', 'leader'
        ))
        create_task('team-a', '대기중 태스크', '설명', 'agent-2', 'scope', 'leader')
        update_task(task['id'], 'in_progress')

        result = json.loads(list_tasks(status='in_progress'))
        assert len(result) == 1
        assert result[0]['title'] == '진행중 태스크'
