"""Durable local inspection jobs; no arbitrary commands or external providers."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import uuid

from .configuration import ConfigStore
from .control import Store, authorize_provider
from .pipeline import inspect_dataset
from .plans import PlanStore, validate_plan

LEASE_SECONDS = 300

def _now():
    return datetime.now(timezone.utc)

class InspectionJobs:
    def __init__(self, database):
        self.store = Store(database)
        self.database = database
        with self.store.connect() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS inspection_jobs (
                id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
                dataset TEXT NOT NULL, status TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
                max_attempts INTEGER NOT NULL, lease_token TEXT, lease_until TEXT,
                result TEXT, error TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)''')

    def create(self, project_id, dataset):
        plan = validate_plan(PlanStore(self.database).get(project_id))
        if plan['steps'] != ['inspect']:
            raise ValueError('only a single inspect step is currently executable')
        root = Path(dataset).resolve()
        if not root.is_dir():
            raise ValueError('dataset must be an existing directory')
        now = _now().isoformat()
        job_id = str(uuid.uuid4())
        with self.store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            project = db.execute('SELECT state FROM projects WHERE id=?', (project_id,)).fetchone()
            if project is None or project['state'] not in {'DRAFT', 'READY'}:
                raise ValueError('project is not available for a new inspection')
            db.execute('INSERT INTO inspection_jobs(id,project_id,dataset,status,max_attempts,created_at,updated_at) VALUES(?,?,?,?,?,?,?)',
                       (job_id, project_id, str(root), 'QUEUED', plan['max_attempts'], now, now))
        return job_id

    def get(self, job_id):
        with self.store.connect() as db:
            row = db.execute('SELECT * FROM inspection_jobs WHERE id=?', (job_id,)).fetchone()
        if row is None:
            raise ValueError('job not found')
        result = dict(row)
        if result['result'] is not None:
            result['result'] = json.loads(result['result'])
        return result

    def cancel(self, job_id):
        now = _now().isoformat()
        with self.store.connect() as db:
            cursor = db.execute("UPDATE inspection_jobs SET status='CANCELLED', lease_token=NULL, lease_until=NULL, updated_at=? WHERE id=? AND status IN ('QUEUED','RUNNING')", (now, job_id))
        if cursor.rowcount != 1:
            raise ValueError('job is not cancellable')
        return self.get(job_id)

    def run(self, job_id):
        authorize_provider(ConfigStore(self.database).get(), 'local')
        token = uuid.uuid4().hex
        now = _now()
        with self.store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT * FROM inspection_jobs WHERE id=?', (job_id,)).fetchone()
            if row is None:
                raise ValueError('job not found')
            expired = row['status'] == 'RUNNING' and row['lease_until'] and row['lease_until'] <= now.isoformat()
            if row['status'] != 'QUEUED' and not expired:
                raise ValueError('job is not available to run')
            if row['attempts'] >= row['max_attempts']:
                db.execute("UPDATE inspection_jobs SET status='FAILED', error=?, lease_token=NULL, lease_until=NULL, updated_at=? WHERE id=?", ('attempt limit reached', now.isoformat(), job_id))
                exhausted = True
            else:
                exhausted = False
            if not exhausted:
                db.execute("UPDATE inspection_jobs SET status='RUNNING', attempts=attempts+1, lease_token=?, lease_until=?, updated_at=? WHERE id=?",
                       (token, (now + timedelta(seconds=LEASE_SECONDS)).isoformat(), now.isoformat(), job_id))
            dataset = row['dataset']
        if exhausted:
            return self.get(job_id)
        try:
            report = inspect_dataset(dataset)[1]
        except (ValueError, OSError) as exc:
            with self.store.connect() as db:
                db.execute("UPDATE inspection_jobs SET status=CASE WHEN attempts < max_attempts THEN 'QUEUED' ELSE 'FAILED' END, error=?, lease_token=NULL, lease_until=NULL, updated_at=? WHERE id=? AND status='RUNNING' AND lease_token=?",
                           (str(exc)[:500], _now().isoformat(), job_id, token))
            return self.get(job_id)
        with self.store.connect() as db:
            db.execute("UPDATE inspection_jobs SET status='SUCCEEDED', result=?, error=NULL, lease_token=NULL, lease_until=NULL, updated_at=? WHERE id=? AND status='RUNNING' AND lease_token=?",
                       (json.dumps(report), _now().isoformat(), job_id, token))
        return self.get(job_id)
