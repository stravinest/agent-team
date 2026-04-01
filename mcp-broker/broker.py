'''
에이전트 관리 브로커
- 에이전트 등록, 해제, 목록 조회
- MCP 서버로 실행 가능
'''
from mcp.server.fastmcp import FastMCP
from db import init_db, get_connection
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


if __name__ == '__main__':
    mcp.run(transport='stdio')
