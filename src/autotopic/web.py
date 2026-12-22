"""Local-only dashboard API for projects and inspection jobs."""
import ipaddress
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .control import Store
from .jobs import InspectionJobs
from .plans import PlanStore
from .monitor import Monitor
from .recovery import Recovery


class ProjectInput(BaseModel):
    objective: str = Field(min_length=1, max_length=500)
    intended_use: str = Field(min_length=1, max_length=500)


class JobInput(BaseModel):
    project_id: str = Field(min_length=1, max_length=100)
    dataset: str = Field(min_length=1, max_length=4096)


def create_app(database):
    store = Store(database)
    jobs = InspectionJobs(database)
    plans = PlanStore(database)
    monitor = Monitor(database)
    recovery = Recovery(database)
    app = FastAPI(title='AutoTopic local dashboard', docs_url=None, redoc_url=None, openapi_url=None)
    static = Path(__file__).parent / 'static'

    @app.middleware('http')
    async def local_origin(request: Request, call_next):
        try:
            peer = ipaddress.ip_address(request.client.host) if request.client else None
        except ValueError:
            peer = None
        if peer is None or not peer.is_loopback:
            return JSONResponse({'detail': 'Loopback connection required'}, status_code=403)
        host = request.url.hostname
        if host not in ('127.0.0.1', 'localhost', '::1'):
            return JSONResponse({'detail': 'Local host required'}, status_code=403)
        if request.method not in ('GET', 'HEAD', 'OPTIONS'):
            origin = request.headers.get('origin', '')
            try:
                parsed = urlsplit(origin)
            except ValueError:
                return JSONResponse({'detail': 'Invalid origin'}, status_code=403)
            if parsed.scheme != request.url.scheme or parsed.netloc != request.headers.get('host') or parsed.path not in ('', '/'):
                return JSONResponse({'detail': 'Same-origin request required'}, status_code=403)
        response = await call_next(request)
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Content-Security-Policy'] = "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
        return response

    @app.get('/')
    def index():
        return FileResponse(static / 'index.html')

    @app.get('/api/overview')
    def overview():
        with store.connect() as db:
            projects = [dict(r) for r in db.execute('SELECT id,spec,state,revision,created_at FROM projects ORDER BY created_at DESC LIMIT 100')]
            job_rows = [dict(r) for r in db.execute('SELECT id,project_id,status,attempts,max_attempts,created_at,updated_at,error FROM inspection_jobs ORDER BY created_at DESC LIMIT 100')]
            totals = {'projects': db.execute('SELECT COUNT(*) FROM projects').fetchone()[0], 'jobs': db.execute('SELECT COUNT(*) FROM inspection_jobs').fetchone()[0], 'complete': db.execute("SELECT COUNT(*) FROM inspection_jobs WHERE status='SUCCEEDED'").fetchone()[0]}
        import json
        for project in projects:
            project['spec'] = json.loads(project['spec'])
        return {'projects': projects, 'jobs': job_rows, 'totals': totals, 'incidents': monitor.list('OPEN')}

    @app.post('/api/incidents/scan')
    def scan_incidents():
        return monitor.scan()

    @app.post('/api/incidents/{incident_id}/recover')
    def recover_incident(incident_id: str):
        try:
            return recovery.recover(incident_id)
        except (ValueError, OSError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get('/api/jobs/{job_id}')
    def show_job(job_id: str):
        try:
            return jobs.get(job_id)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post('/api/projects', status_code=201)
    def create_project(value: ProjectInput):
        try:
            identifier = plans.create_project({'objective': value.objective, 'intended_use': value.intended_use, 'task': 'image_classification'}, {'steps': ['inspect'], 'max_attempts': 2})
            return store.get(identifier)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post('/api/jobs', status_code=201)
    def create_job(value: JobInput):
        try:
            return jobs.get(jobs.create(value.project_id, value.dataset))
        except (ValueError, OSError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post('/api/jobs/{job_id}/run')
    def run_job(job_id: str):
        try:
            return jobs.run(job_id)
        except (ValueError, OSError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post('/api/jobs/{job_id}/cancel')
    def cancel_job(job_id: str):
        try:
            return jobs.cancel(job_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    app.mount('/static', StaticFiles(directory=static), name='static')
    return app
