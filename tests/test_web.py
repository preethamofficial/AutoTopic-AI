import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from autotopic.web import create_app
from autotopic.jobs import InspectionJobs

class DashboardTests(unittest.TestCase):
    def test_local_project_and_inspection_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dataset = root / 'images'
            dataset.mkdir()
            client = TestClient(create_app(root / 'state.sqlite'), base_url='http://127.0.0.1:8787', client=('127.0.0.1', 50000))
            origin = {'Origin': 'http://127.0.0.1:8787'}
            self.assertEqual(client.get('/').status_code, 200)
            self.assertEqual(client.get('/static/app.js').status_code, 200)
            project = client.post('/api/projects', headers=origin, json={'objective':'sort waste', 'intended_use':'human review'})
            self.assertEqual(project.status_code, 201, project.text)
            identifier = project.json()['id']
            job = client.post('/api/jobs', headers=origin, json={'project_id':identifier, 'dataset':str(dataset)})
            self.assertEqual(job.status_code, 201, job.text)
            job_id = job.json()['id']
            result = client.post(f'/api/jobs/{job_id}/run', headers=origin, json={})
            self.assertEqual(result.status_code, 200, result.text)
            self.assertEqual(result.json()['status'], 'SUCCEEDED')
            self.assertEqual(result.json()['result']['usable_images'], 0)
            overview = client.get('/api/overview').json()
            self.assertEqual(overview['totals'], {'projects':1, 'jobs':1, 'complete':1})
            broken = client.post('/api/jobs', headers=origin, json={'project_id':identifier, 'dataset':str(dataset)}).json()['id']
            dataset.rmdir()
            self.assertEqual(client.post(f'/api/jobs/{broken}/run', headers=origin, json={}).json()['status'], 'QUEUED')
            self.assertEqual(client.post(f'/api/jobs/{broken}/run', headers=origin, json={}).json()['status'], 'FAILED')
            self.assertEqual(client.post('/api/incidents/scan', headers=origin, json={}).json()['open'], 1)
            self.assertEqual(client.get('/api/overview').json()['incidents'][0]['code'], 'JOB_FAILED')
            dataset.mkdir()
            retry_job = client.post('/api/jobs', headers=origin, json={'project_id':identifier, 'dataset':str(dataset)}).json()['id']
            with InspectionJobs(root / 'state.sqlite').store.connect() as conn:
                conn.execute("UPDATE inspection_jobs SET status='RUNNING',attempts=1,lease_until='2000-01-01T00:00:00+00:00' WHERE id=?", (retry_job,))
            client.post('/api/incidents/scan', headers=origin, json={})
            incidents = client.get('/api/overview').json()['incidents']
            expired = next(i for i in incidents if i['code'] == 'LEASE_EXPIRED')
            recovered = client.post(f"/api/incidents/{expired['id']}/recover", headers=origin, json={})
            self.assertEqual(recovered.status_code, 200, recovered.text)
            self.assertEqual(recovered.json()['status'], 'SUCCEEDED')


            self.assertEqual(client.post('/api/projects', json={'objective':'x', 'intended_use':'x'}).status_code, 403)
            self.assertEqual(client.post('/api/projects', headers={'Origin':'https://example.com'}, json={'objective':'x','intended_use':'x'}).status_code, 403)
            self.assertEqual(client.get('/api/overview', headers={'Host':'example.com'}).status_code, 403)
            self.assertEqual(client.post('/api/projects', headers={'Origin':'http://[bad'}, json={'objective':'x','intended_use':'x'}).status_code, 403)
            remote = TestClient(create_app(root / 'remote.sqlite'), base_url='http://127.0.0.1:8787', client=('198.51.100.7', 50000))
            self.assertEqual(remote.get('/api/overview').status_code, 403)
