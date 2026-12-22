"""Local inspection incident detection and durable status history."""
from datetime import datetime, timezone
import uuid
from .jobs import InspectionJobs


def now_iso():
    return datetime.now(timezone.utc).isoformat()


class Monitor:
    def __init__(self, database):
        self.jobs = InspectionJobs(database)
        self.store = self.jobs.store
        with self.store.connect() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS incidents (
                    id TEXT PRIMARY KEY, job_id TEXT NOT NULL REFERENCES inspection_jobs(id),
                    code TEXT NOT NULL, status TEXT NOT NULL,
                    detail TEXT NOT NULL, created_at TEXT NOT NULL, resolved_at TEXT);
                CREATE UNIQUE INDEX IF NOT EXISTS one_open_incident_per_job_code
                    ON incidents(job_id,code) WHERE status='OPEN';
            ''')

    def scan(self):
        """Identify failed or expired inspection jobs; resolve when the condition clears."""
        now = now_iso()
        with self.store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            rows = db.execute('SELECT id,status,lease_until,error FROM inspection_jobs').fetchall()
            active = {}
            for row in rows:
                if row['status'] == 'FAILED':
                    active[(row['id'], 'JOB_FAILED')] = row['error'] or 'Inspection failed.'
                elif row['status'] == 'RUNNING' and row['lease_until'] and row['lease_until'] <= now:
                    active[(row['id'], 'LEASE_EXPIRED')] = 'Inspection lease expired; its worker may have stopped or may still be running.'
            existing = db.execute("SELECT id,job_id,code FROM incidents WHERE status='OPEN'").fetchall()
            existing_keys = {(row['job_id'], row['code']): row['id'] for row in existing}
            created = resolved = 0
            for key, detail in active.items():
                if key not in existing_keys:
                    db.execute('INSERT INTO incidents(id,job_id,code,status,detail,created_at) VALUES(?,?,?,?,?,?)',
                               (str(uuid.uuid4()), key[0], key[1], 'OPEN', detail, now))
                    created += 1
            for key, identifier in existing_keys.items():
                if key not in active:
                    db.execute("UPDATE incidents SET status='RESOLVED',resolved_at=? WHERE id=? AND status='OPEN'", (now, identifier))
                    resolved += 1
        return {'opened': created, 'resolved': resolved, 'open': len(active)}

    def list(self, status=None):
        if status not in (None, 'OPEN', 'RESOLVED'):
            raise ValueError('unsupported incident status')
        with self.store.connect() as db:
            if status is None:
                rows = db.execute('SELECT * FROM incidents ORDER BY created_at DESC LIMIT 200').fetchall()
            else:
                rows = db.execute('SELECT * FROM incidents WHERE status=? ORDER BY created_at DESC LIMIT 200', (status,)).fetchall()
        return [dict(row) for row in rows]
