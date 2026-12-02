"""Append-only review decisions; quarantine is a designation, not a file move."""
from datetime import datetime, timezone
import json
from .control import Store

class ReviewLog:
    def __init__(self, path):
        self.store = Store(path)
        with self.store.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS review_decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT NOT NULL REFERENCES projects(id),
                issue TEXT NOT NULL, decision TEXT NOT NULL, rationale TEXT NOT NULL, created_at TEXT NOT NULL)""")

    def record(self, project_id, issue, decision, rationale):
        if not isinstance(issue, dict) or not isinstance(issue.get('path'), str) or not issue['path'].strip() or not isinstance(issue.get('reason'), str) or not issue['reason'].strip():
            raise ValueError('issue requires a path and reason')
        if decision not in ('quarantine', 'retain', 'reopen') or not isinstance(rationale, str) or not rationale.strip():
            raise ValueError('valid decision and rationale required')
        with self.store.connect() as db:
            cursor = db.execute('INSERT INTO review_decisions(project_id,issue,decision,rationale,created_at) VALUES(?,?,?,?,?)',
                (project_id, json.dumps(issue), decision, rationale, datetime.now(timezone.utc).isoformat()))
            return cursor.lastrowid

    def list(self, project_id):
        with self.store.connect() as db:
            rows = db.execute('SELECT * FROM review_decisions WHERE project_id=? ORDER BY id', (project_id,)).fetchall()
            return [{**dict(row), 'issue': json.loads(row['issue'])} for row in rows]
