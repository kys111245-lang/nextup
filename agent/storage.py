from contextlib import contextmanager
from datetime import datetime,timezone
from pathlib import Path
import json,os,sqlite3
from threading import RLock
from .events import redact

ROOT=Path(__file__).resolve().parent.parent

class AgentStore:
    def __init__(self,path=None):self.path=Path(path or os.getenv('RADAR_AGENT_DB',str(ROOT/'data/agent.sqlite3')))
    @contextmanager
    def db(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        db=sqlite3.connect(self.path,timeout=15);db.row_factory=sqlite3.Row
        try:
            db.executescript('''CREATE TABLE IF NOT EXISTS memories(session_id TEXT PRIMARY KEY, summary TEXT NOT NULL, updated_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS events(event_id INTEGER PRIMARY KEY AUTOINCREMENT,session_id TEXT NOT NULL,request_id TEXT NOT NULL,sequence INTEGER NOT NULL,timestamp TEXT NOT NULL,body TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS event_session ON events(session_id,event_id);
            CREATE TABLE IF NOT EXISTS preparation_plans(
                session_id TEXT NOT NULL,id TEXT NOT NULL,day TEXT NOT NULL,start TEXT NOT NULL,
                end TEXT NOT NULL,body TEXT NOT NULL,PRIMARY KEY(session_id,id));
            CREATE INDEX IF NOT EXISTS preparation_day ON preparation_plans(session_id,day,start);''')
            yield db;db.commit()
        except Exception:db.rollback();raise
        finally:db.close()
    def memory(self,session_id):
        with self.db() as db:r=db.execute('SELECT summary FROM memories WHERE session_id=?',(session_id,)).fetchone()
        return json.loads(r['summary']) if r else {}
    def save_memory(self,session_id,summary):
        with self.db() as db:db.execute('INSERT INTO memories VALUES(?,?,?) ON CONFLICT(session_id) DO UPDATE SET summary=excluded.summary,updated_at=excluded.updated_at',
              (session_id,json.dumps(redact(summary),ensure_ascii=False),datetime.now(timezone.utc).isoformat()))
    def append(self,event):
        with self.db() as db:db.execute('INSERT INTO events(session_id,request_id,sequence,timestamp,body) VALUES(?,?,?,?,?)',
              (event['session_id'],event['request_id'],event['sequence'],event['timestamp'],json.dumps(event,ensure_ascii=False)))
    def sessions(self):
        with self.db() as db:rows=db.execute('SELECT session_id,COUNT(*) event_count,COUNT(DISTINCT request_id) request_count,MAX(timestamp) updated_at FROM events GROUP BY session_id ORDER BY MAX(event_id) DESC LIMIT 100').fetchall()
        return [dict(r) for r in rows]
    def logs(self,session_id):
        with self.db() as db:rows=db.execute('SELECT body FROM events WHERE session_id=? ORDER BY event_id',(session_id,)).fetchall()
        return [json.loads(r['body']) for r in rows]
    def request_logs(self, session_id, request_id):
        with self.db() as db:
            rows = db.execute(
                'SELECT body FROM events WHERE session_id=? AND request_id=? ORDER BY event_id',
                (session_id, request_id),
            )
            return [json.loads(row['body']) for row in rows]
    def delete_logs(self,session_id):
        with self.db() as db:return db.execute('DELETE FROM events WHERE session_id=?',(session_id,)).rowcount
    def delete_memory(self,session_id):
        with self.db() as db:return db.execute('DELETE FROM memories WHERE session_id=?',(session_id,)).rowcount

# 로컬 앱 전체 실행을 직렬화해 같은 세션의 후속 조건이 덮이는 일을 방지한다.
RUN_LOCK=RLock()
