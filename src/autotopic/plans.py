"""Validated, persisted workflow plans. Plans describe intent; they do not execute jobs."""
import json
import uuid
from datetime import datetime, timezone

from .control import Store

ALLOWED_STEPS = ("inspect", "manifest", "train", "predict")
MAX_ATTEMPTS = 3


def validate_plan(plan):
    if not isinstance(plan, dict) or set(plan) != {"steps", "max_attempts"}:
        raise ValueError("plan requires only steps and max_attempts")
    steps, attempts = plan["steps"], plan["max_attempts"]
    if not isinstance(steps, list) or not steps or any(type(s) is not str or s not in ALLOWED_STEPS for s in steps):
        raise ValueError("steps must be nonempty and allowlisted")
    if len(steps) > len(ALLOWED_STEPS) or len(set(steps)) != len(steps):
        raise ValueError("duplicate or excessive steps")
    if type(attempts) is not int or not 1 <= attempts <= MAX_ATTEMPTS:
        raise ValueError("max_attempts must be between 1 and 3")
    return {"steps": list(steps), "max_attempts": attempts}


class PlanStore:
    def __init__(self, path):
        self.store = Store(path)
        with self.store.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS plans (project_id TEXT PRIMARY KEY REFERENCES projects(id), plan TEXT NOT NULL, created_at TEXT NOT NULL)")

    def save(self, project_id, plan):
        plan = validate_plan(plan)
        now = datetime.now(timezone.utc).isoformat()
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            project = db.execute("SELECT state FROM projects WHERE id=?", (project_id,)).fetchone()
            if project is None or project["state"] != "DRAFT":
                raise ValueError("plan requires an existing draft project")
            if db.execute("SELECT 1 FROM plans WHERE project_id=?", (project_id,)).fetchone():
                raise ValueError("plan already exists")
            db.execute("INSERT INTO plans VALUES(?,?,?)", (project_id, json.dumps(plan), now))
            db.execute("INSERT INTO events(project_id,event,detail,created_at) VALUES(?,?,?,?)", (project_id, "PLAN_CREATED", json.dumps(plan), now))
        return plan

    def create_project(self, spec, plan):
        """Create a project and initial plan together or leave neither behind."""
        self.store.validate_spec(spec)
        plan = validate_plan(plan)
        identifier = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        with self.store.connect() as db:
            db.execute("INSERT INTO projects(id,spec,state,created_at) VALUES(?,?,?,?)", (identifier, json.dumps(spec), "DRAFT", now))
            db.execute("INSERT INTO events(project_id,event,detail,created_at) VALUES(?,?,?,?)", (identifier, "CREATED", "{}", now))
            db.execute("INSERT INTO plans(project_id,plan,created_at) VALUES(?,?,?)", (identifier, json.dumps(plan), now))
            db.execute("INSERT INTO events(project_id,event,detail,created_at) VALUES(?,?,?,?)", (identifier, "PLAN_CREATED", json.dumps(plan), now))
        return identifier

    def get(self, project_id):
        with self.store.connect() as db:
            row = db.execute("SELECT plan FROM plans WHERE project_id=?", (project_id,)).fetchone()
            if row is None:
                raise ValueError("plan not found")
            return json.loads(row["plan"])
