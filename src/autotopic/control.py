"""Local execution policy and durable, explicitly controlled workflows."""
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
import json
import os
from pathlib import Path
import sqlite3
import uuid


class Mode(str, Enum):
    OFFLINE_LOCAL = "OFFLINE_LOCAL"
    FREE_ONLY = "FREE_ONLY"


@dataclass(frozen=True)
class Settings:
    mode: Mode = Mode.FREE_ONLY
    compute: str = "AUTO"
    max_external_inr: int = 0

    def __post_init__(self):
        if not isinstance(self.mode, Mode):
            raise ValueError("unsupported execution mode")
        if self.compute not in {"AUTO", "CPU"} or type(self.max_external_inr) is not int or self.max_external_inr != 0:
            raise ValueError("only AUTO/CPU and zero external spending are supported")

    def authorize(self, operation):
        # No network provider is implemented or approved, even in FREE_ONLY.
        if operation not in {"local_read", "local_compute", "local_write"}:
            raise PermissionError("operation is not an approved local operation")


# This registry is intentionally closed: a provider is never enabled by a key.
PROVIDERS = {"local": {"operation": "local_compute", "external": False}}

def authorize_provider(settings, name):
    if not isinstance(settings, Settings):
        raise TypeError("validated settings required")
    provider = PROVIDERS.get(name)
    if provider is None:
        raise PermissionError("provider is not approved")
    settings.authorize(provider["operation"])
    return dict(provider)


def resources():
    result = {"logical_cpus": os.cpu_count(), "selected_compute": "CPU",
              "reason": "the current scikit-learn baseline supports CPU only",
              "gpu_status": "not checked; no GPU execution adapter is implemented"}
    return result


TRANSITIONS = {
    "DRAFT": {"READY", "CANCELLED"},
    "READY": {"RUNNING", "CANCELLED"},
    "RUNNING": {"SUCCEEDED", "FAILED", "CANCELLED"},
    "FAILED": {"READY", "CANCELLED"},
    "SUCCEEDED": set(), "CANCELLED": set(),
}


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY, spec TEXT NOT NULL, state TEXT NOT NULL,
                    revision INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT NOT NULL,
                    event TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL,
                    FOREIGN KEY(project_id) REFERENCES projects(id)
                );
            """)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def validate_spec(spec):
        if not isinstance(spec, dict):
            raise ValueError("specification must be an object")
        for key in ("objective", "intended_use", "task"):
            if not isinstance(spec.get(key), str) or not spec[key].strip():
                raise ValueError(f"{key} is required")
        if spec["task"] != "image_classification":
            raise ValueError("unsupported task; only image_classification is available")

    def create(self, spec):
        self.validate_spec(spec)
        identifier = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as db:
            db.execute("INSERT INTO projects(id,spec,state,created_at) VALUES(?,?,?,?)",
                       (identifier, json.dumps(spec), "DRAFT", now))
            db.execute("INSERT INTO events(project_id,event,detail,created_at) VALUES(?,?,?,?)",
                       (identifier, "CREATED", "{}", now))
        return identifier

    def get(self, identifier):
        with self.connect() as db:
            row = db.execute("SELECT * FROM projects WHERE id=?", (identifier,)).fetchone()
            if row is None:
                raise ValueError("project not found")
            result = dict(row)
            result["spec"] = json.loads(result["spec"])
            result["events"] = [dict(r) for r in db.execute(
                "SELECT event,detail,created_at FROM events WHERE project_id=? ORDER BY id", (identifier,))]
            return result

    def transition(self, identifier, target, expected_revision):
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT state,revision FROM projects WHERE id=?", (identifier,)).fetchone()
            if row is None:
                raise ValueError("project not found")
            if row["revision"] != expected_revision:
                raise ValueError("project was changed; reload before updating")
            if target not in TRANSITIONS[row["state"]]:
                raise ValueError("invalid state transition")
            db.execute("UPDATE projects SET state=?, revision=revision+1 WHERE id=?", (target, identifier))
            db.execute("INSERT INTO events(project_id,event,detail,created_at) VALUES(?,?,?,?)",
                       (identifier, "STATE_CHANGED", json.dumps({"from": row["state"], "to": target}), now))
        return self.get(identifier)
