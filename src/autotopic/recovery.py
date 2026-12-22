"""Explicit, bounded recovery for expired read-only inspections."""
from datetime import datetime, timezone
import uuid
from .monitor import Monitor


def _now():
    return datetime.now(timezone.utc).isoformat()


class Recovery:
    def __init__(self, database):
        self.monitor = Monitor(database)
        self.jobs = self.monitor.jobs
        self.store = self.monitor.store
        with self.store.connect() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS recovery_attempts (
                id TEXT PRIMARY KEY, incident_id TEXT NOT NULL REFERENCES incidents(id),
                job_id TEXT NOT NULL REFERENCES inspection_jobs(id), action TEXT NOT NULL,
                status TEXT NOT NULL, detail TEXT NOT NULL, started_at TEXT NOT NULL, completed_at TEXT)''')

    def recover(self, incident_id):
        now = _now()
        attempt = str(uuid.uuid4())
        with self.store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('''SELECT i.job_id,i.code,i.status AS incident_status,j.status AS job_status,j.lease_until
                                FROM incidents i JOIN inspection_jobs j ON j.id=i.job_id WHERE i.id=?''', (incident_id,)).fetchone()
            if row is None or row['incident_status'] != 'OPEN' or row['code'] != 'LEASE_EXPIRED':
                raise ValueError('only an open expired-inspection incident can be recovered')
            if row['job_status'] != 'RUNNING' or not row['lease_until'] or row['lease_until'] > now:
                raise ValueError('inspection lease is not expired')
            job_id = row['job_id']
            db.execute('INSERT INTO recovery_attempts(id,incident_id,job_id,action,status,detail,started_at) VALUES(?,?,?,?,?,?,?)',
                       (attempt, incident_id, job_id, 'RETRY_READ_ONLY_INSPECTION', 'STARTED', '', now))
        try:
            job = self.jobs.run(job_id)
            outcome = 'SUCCEEDED' if job['status'] == 'SUCCEEDED' else 'NOT_RECOVERED'
            detail = f"Inspection status: {job['status']}"
            self.monitor.scan()
        except Exception as exc:
            with self.store.connect() as db:
                db.execute("UPDATE recovery_attempts SET status='NOT_RECOVERED',detail=?,completed_at=? WHERE id=?", (str(exc)[:500], _now(), attempt))
            raise
        with self.store.connect() as db:
            db.execute('UPDATE recovery_attempts SET status=?,detail=?,completed_at=? WHERE id=?', (outcome, detail, _now(), attempt))
        return {'attempt_id': attempt, 'status': outcome, 'job_id': job_id, 'job_status': job['status']}

    def list(self):
        with self.store.connect() as db:
            return [dict(row) for row in db.execute('SELECT * FROM recovery_attempts ORDER BY started_at DESC LIMIT 200')]
