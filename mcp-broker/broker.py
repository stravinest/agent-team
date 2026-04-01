'''
에이전트 관리 브로커
- 에이전트 등록, 해제, 목록 조회
- MCP 서버로 실행 가능
'''
from mcp.server.fastmcp import FastMCP
from db import init_db, get_connection
from datetime import datetime
import json

mcp = FastMCP('agent-broker')
init_db()


# --- 순수 함수 (테스트 가능) ---

def register_agent(agent_id: str, role: str, team_id: str) -> str:
    '''에이전트를 등록하거나 기존 에이전트 정보를 갱신한다'''
    conn = get_connection()
    conn.execute(
        'INSERT OR REPLACE INTO agents (id, role, team_id) VALUES (?, ?, ?)',
        (agent_id, role, team_id)
    )
    conn.commit()
    conn.close()
    return f'{agent_id} ({role}) -> {team_id} 등록 완료'


def unregister_agent(agent_id: str) -> str:
    '''에이전트를 해제한다. 존재하지 않으면 안내 메시지를 반환한다'''
    conn = get_connection()
    cursor = conn.execute('DELETE FROM agents WHERE id = ?', (agent_id,))
    conn.commit()
    deleted = cursor.rowcount
    conn.close()

    if deleted == 0:
        return '존재하지 않는 에이전트'
    return '해제 완료'


def list_agents(team_id: str = None) -> str:
    '''에이전트 목록을 JSON 문자열로 반환한다. team_id가 주어지면 해당 팀만 조회한다'''
    conn = get_connection()
    if team_id:
        cursor = conn.execute('SELECT * FROM agents WHERE team_id = ?', (team_id,))
    else:
        cursor = conn.execute('SELECT * FROM agents')

    rows = cursor.fetchall()
    result = [dict(row) for row in rows]
    conn.close()
    return json.dumps(result, ensure_ascii=False)


def send_message(from_id: str, to_id: str, content: str, msg_type: str = 'chat') -> str:
    '''메시지를 전송한다. from_id에서 to_id로 content를 보낸다'''
    conn = get_connection()
    conn.execute(
        'INSERT INTO messages (from_id, to_id, content, type) VALUES (?, ?, ?, ?)',
        (from_id, to_id, content, msg_type)
    )
    conn.commit()
    conn.close()
    return f'{to_id}에게 전송 완료'


def broadcast(from_id: str, content: str, team_id: str = None) -> str:
    '''발신자를 제외한 전체 에이전트에게 메시지를 전송한다. team_id가 주어지면 해당 팀만 대상으로 한다'''
    conn = get_connection()
    if team_id:
        cursor = conn.execute(
            'SELECT id FROM agents WHERE id != ? AND team_id = ?',
            (from_id, team_id)
        )
    else:
        cursor = conn.execute(
            'SELECT id FROM agents WHERE id != ?',
            (from_id,)
        )

    recipients = [row['id'] for row in cursor.fetchall()]
    for recipient in recipients:
        conn.execute(
            'INSERT INTO messages (from_id, to_id, content, type) VALUES (?, ?, ?, ?)',
            (from_id, recipient, content, 'broadcast')
        )
    conn.commit()
    conn.close()
    count = len(recipients)
    return f'{count}명에게 브로드캐스트 완료'


def receive_messages(agent_id: str) -> str:
    '''읽지 않은 메시지를 수신하고 읽음 처리한다. 메시지가 없으면 안내 메시지를 반환한다'''
    conn = get_connection()
    cursor = conn.execute(
        'SELECT * FROM messages WHERE to_id = ? AND read = 0 ORDER BY created_at',
        (agent_id,)
    )
    rows = cursor.fetchall()

    if not rows:
        conn.close()
        return '새 메시지 없음'

    result = [dict(row) for row in rows]
    message_ids = [row['id'] for row in rows]
    placeholders = ','.join('?' * len(message_ids))
    conn.execute(
        f'UPDATE messages SET read = 1 WHERE id IN ({placeholders})',
        message_ids
    )
    conn.commit()
    conn.close()
    return json.dumps(result, ensure_ascii=False)


def poll_messages(agent_id: str, interval: int = 5) -> str:
    '''에이전트의 폴링 설정을 업데이트하고 반환한다'''
    conn = get_connection()
    conn.execute(
        'UPDATE agents SET auto_poll = 1, poll_interval = ? WHERE id = ?',
        (interval, agent_id)
    )
    conn.commit()

    cursor = conn.execute(
        'SELECT auto_poll, poll_interval FROM agents WHERE id = ?',
        (agent_id,)
    )
    row = cursor.fetchone()
    conn.close()

    result = {
        'agent_id': agent_id,
        'auto_poll': row['auto_poll'],
        'poll_interval': row['poll_interval'],
    }
    return json.dumps(result, ensure_ascii=False)


def create_task(team_id: str, title: str, description: str, assignee: str, scope: str, created_by: str) -> str:
    '''태스크를 생성하고 생성된 태스크 정보를 JSON으로 반환한다'''
    conn = get_connection()
    cursor = conn.execute(
        'INSERT INTO tasks (team_id, title, description, assignee, scope, created_by) VALUES (?, ?, ?, ?, ?, ?)',
        (team_id, title, description, assignee, scope, created_by)
    )
    task_id = cursor.lastrowid
    conn.commit()
    conn.close()

    result = {
        'id': task_id,
        'title': title,
        'assignee': assignee,
        'status': 'pending',
        'scope': scope,
    }
    return json.dumps(result, ensure_ascii=False)


def update_task(task_id: int, status: str, result: str = None) -> str:
    '''태스크 상태를 변경한다. 존재하지 않으면 에러 메시지를 반환한다'''
    conn = get_connection()
    now = datetime.now().isoformat()

    if result is not None:
        conn.execute(
            'UPDATE tasks SET status = ?, result = ?, updated_at = ? WHERE id = ?',
            (status, result, now, task_id)
        )
    else:
        conn.execute(
            'UPDATE tasks SET status = ?, updated_at = ? WHERE id = ?',
            (status, now, task_id)
        )
    conn.commit()

    cursor = conn.execute('SELECT * FROM tasks WHERE id = ?', (task_id,))
    row = cursor.fetchone()
    conn.close()

    if row is None:
        return f'존재하지 않는 태스크: {task_id}'

    return json.dumps(dict(row), ensure_ascii=False)


def get_my_tasks(agent_id: str) -> str:
    '''에이전트에게 할당된 태스크 목록을 JSON으로 반환한다'''
    conn = get_connection()
    cursor = conn.execute(
        'SELECT * FROM tasks WHERE assignee = ? ORDER BY created_at',
        (agent_id,)
    )
    rows = cursor.fetchall()
    task_list = [dict(row) for row in rows]
    conn.close()
    return json.dumps(task_list, ensure_ascii=False)


def list_tasks(team_id: str = None, status: str = None) -> str:
    '''태스크 목록을 JSON으로 반환한다. team_id, status로 필터링할 수 있다'''
    conn = get_connection()
    query = 'SELECT * FROM tasks WHERE 1=1'
    params = []

    if team_id:
        query += ' AND team_id = ?'
        params.append(team_id)
    if status:
        query += ' AND status = ?'
        params.append(status)

    query += ' ORDER BY created_at'
    cursor = conn.execute(query, params)
    rows = cursor.fetchall()
    task_list = [dict(row) for row in rows]
    conn.close()
    return json.dumps(task_list, ensure_ascii=False)


# --- MCP 래퍼 ---

@mcp.tool()
def mcp_register_agent(agent_id: str, role: str, team_id: str) -> str:
    '''에이전트를 팀에 등록한다'''
    return register_agent(agent_id, role, team_id)


@mcp.tool()
def mcp_unregister_agent(agent_id: str) -> str:
    '''등록된 에이전트를 해제한다'''
    return unregister_agent(agent_id)


@mcp.tool()
def mcp_list_agents(team_id: str = None) -> str:
    '''에이전트 목록을 조회한다. team_id를 지정하면 해당 팀만 조회한다'''
    return list_agents(team_id)


@mcp.tool()
def mcp_send_message(from_id: str, to_id: str, content: str, msg_type: str = 'chat') -> str:
    '''에이전트 간 1대1 메시지를 전송한다'''
    return send_message(from_id, to_id, content, msg_type)


@mcp.tool()
def mcp_broadcast(from_id: str, content: str, team_id: str = None) -> str:
    '''전체 에이전트에게 브로드캐스트 메시지를 전송한다'''
    return broadcast(from_id, content, team_id)


@mcp.tool()
def mcp_receive_messages(agent_id: str) -> str:
    '''읽지 않은 메시지를 수신한다'''
    return receive_messages(agent_id)


@mcp.tool()
def mcp_poll_messages(agent_id: str, interval: int = 5) -> str:
    '''메시지 폴링 설정을 변경한다'''
    return poll_messages(agent_id, interval)


@mcp.tool()
def mcp_create_task(team_id: str, title: str, description: str, assignee: str, scope: str, created_by: str) -> str:
    '''새 태스크를 생성한다'''
    return create_task(team_id, title, description, assignee, scope, created_by)


@mcp.tool()
def mcp_update_task(task_id: int, status: str, result: str = None) -> str:
    '''태스크 상태를 변경한다'''
    return update_task(task_id, status, result)


@mcp.tool()
def mcp_get_my_tasks(agent_id: str) -> str:
    '''내게 할당된 태스크를 조회한다'''
    return get_my_tasks(agent_id)


@mcp.tool()
def mcp_list_tasks(team_id: str = None, status: str = None) -> str:
    '''태스크 목록을 조회한다. team_id, status로 필터링할 수 있다'''
    return list_tasks(team_id, status)


if __name__ == '__main__':
    mcp.run(transport='stdio')
