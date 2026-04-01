'''
메시지 통신 툴 테스트
- 메시지 전송, 브로드캐스트, 수신, 폴링 기능 검증
'''
import json
import os
import pytest

from db import init_db, get_connection, DB_PATH
from broker import (
    register_agent,
    send_message,
    broadcast,
    receive_messages,
    poll_messages,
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


class TestSendMessage:
    '''send_message 함수 테스트'''

    def test_1대1_메시지를_전송할_수_있다(self):
        '''send_message 호출 시 수신자에게 전송 완료 메시지를 반환해야 한다'''
        result = send_message('agent-1', 'agent-2', '안녕하세요')
        assert 'agent-2' in result
        assert '전송 완료' in result

        # DB에 메시지가 저장되었는지 확인한다
        conn = get_connection()
        cursor = conn.execute(
            'SELECT * FROM messages WHERE from_id = ? AND to_id = ?',
            ('agent-1', 'agent-2')
        )
        row = cursor.fetchone()
        conn.close()

        assert row is not None
        assert row['content'] == '안녕하세요'

    def test_기본_type은_chat이다(self):
        '''msg_type을 지정하지 않으면 기본값 chat으로 저장되어야 한다'''
        send_message('agent-1', 'agent-2', '테스트 메시지')

        conn = get_connection()
        cursor = conn.execute(
            'SELECT * FROM messages WHERE from_id = ? AND to_id = ?',
            ('agent-1', 'agent-2')
        )
        row = cursor.fetchone()
        conn.close()

        assert row['type'] == 'chat'


class TestBroadcast:
    '''broadcast 함수 테스트'''

    def test_전체_에이전트에게_브로드캐스트할_수_있다(self):
        '''team_id를 지정하지 않으면 발신자를 제외한 전체 에이전트에게 전송해야 한다'''
        register_agent('sender', 'planner', 'team-a')
        register_agent('recv-1', 'executor', 'team-a')
        register_agent('recv-2', 'debugger', 'team-b')

        result = broadcast('sender', '전체 공지')
        assert '2명에게 브로드캐스트 완료' in result

        # DB에 2개의 메시지가 저장되었는지 확인한다
        conn = get_connection()
        cursor = conn.execute(
            'SELECT * FROM messages WHERE from_id = ?',
            ('sender',)
        )
        rows = cursor.fetchall()
        conn.close()

        assert len(rows) == 2
        recipients = {row['to_id'] for row in rows}
        assert recipients == {'recv-1', 'recv-2'}

    def test_team_id를_지정하면_해당_팀에만_브로드캐스트한다(self):
        '''team_id를 지정하면 해당 팀의 에이전트에게만 전송해야 한다 (발신자 제외)'''
        register_agent('sender', 'planner', 'team-a')
        register_agent('recv-1', 'executor', 'team-a')
        register_agent('recv-2', 'debugger', 'team-b')

        result = broadcast('sender', '팀 공지', team_id='team-a')
        assert '1명에게 브로드캐스트 완료' in result

        conn = get_connection()
        cursor = conn.execute(
            'SELECT * FROM messages WHERE from_id = ?',
            ('sender',)
        )
        rows = cursor.fetchall()
        conn.close()

        assert len(rows) == 1
        assert rows[0]['to_id'] == 'recv-1'


class TestReceiveMessages:
    '''receive_messages 함수 테스트'''

    def test_읽지_않은_메시지만_수신한다(self):
        '''읽지 않은 메시지만 반환하고, 수신 후 읽음 처리되어야 한다'''
        send_message('agent-1', 'agent-2', '첫 번째 메시지')
        send_message('agent-1', 'agent-2', '두 번째 메시지')

        result = json.loads(receive_messages('agent-2'))
        assert len(result) == 2
        assert result[0]['content'] == '첫 번째 메시지'
        assert result[1]['content'] == '두 번째 메시지'

        # 한 번 더 수신하면 새 메시지 없음을 반환해야 한다
        result2 = receive_messages('agent-2')
        assert '새 메시지 없음' in result2

    def test_메시지가_없으면_안내_메시지를_반환한다(self):
        '''수신할 메시지가 없으면 안내 메시지를 반환해야 한다'''
        result = receive_messages('agent-lonely')
        assert '새 메시지 없음' in result


class TestPollMessages:
    '''poll_messages 함수 테스트'''

    def test_폴링_설정을_반환한다(self):
        '''poll_messages 호출 시 에이전트의 폴링 설정을 JSON으로 반환해야 한다'''
        register_agent('agent-poll', 'executor', 'team-a')

        result = json.loads(poll_messages('agent-poll', interval=10))
        assert result['agent_id'] == 'agent-poll'
        assert result['auto_poll'] == 1
        assert result['poll_interval'] == 10
