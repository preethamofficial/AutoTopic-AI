import tempfile
import unittest
from pathlib import Path
from autotopic.control import Store
from autotopic.jobs import InspectionJobs
from autotopic.plans import PlanStore
from autotopic.monitor import Monitor
from autotopic.recovery import Recovery

class RecoveryTests(unittest.TestCase):
    def test_expired_inspection_recovered_and_audited(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'state.sqlite'
            data = Path(tmp) / 'data'
            data.mkdir()
            project = Store(db).create({'objective':'sort','intended_use':'review','task':'image_classification'})
            PlanStore(db).save(project, {'steps':['inspect'], 'max_attempts':2})
            jobs = InspectionJobs(db)
            job = jobs.create(project, data)
            with jobs.store.connect() as conn:
                conn.execute("UPDATE inspection_jobs SET status='RUNNING',attempts=1,lease_until='2000-01-01T00:00:00+00:00' WHERE id=?", (job,))
            monitor = Monitor(db)
            monitor.scan()
            incident = monitor.list('OPEN')[0]['id']
            recovery = Recovery(db)
            result = recovery.recover(incident)
            self.assertEqual(result['status'], 'SUCCEEDED')
            self.assertEqual(jobs.get(job)['attempts'], 2)
            self.assertEqual(Recovery(db).list()[0]['action'], 'RETRY_READ_ONLY_INSPECTION')
            self.assertEqual(Monitor(db).list('OPEN'), [])
            with self.assertRaises(ValueError):
                recovery.recover(incident)

    def test_retry_limit_is_not_bypassed(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'state.sqlite'
            data = Path(tmp) / 'data'
            data.mkdir()
            project = Store(db).create({'objective':'sort','intended_use':'review','task':'image_classification'})
            PlanStore(db).save(project, {'steps':['inspect'], 'max_attempts':1})
            jobs = InspectionJobs(db)
            job = jobs.create(project, data)
            with jobs.store.connect() as conn:
                conn.execute("UPDATE inspection_jobs SET status='RUNNING',attempts=1,lease_until='2000-01-01T00:00:00+00:00' WHERE id=?", (job,))
            monitor = Monitor(db)
            monitor.scan()
            result = Recovery(db).recover(monitor.list('OPEN')[0]['id'])
            self.assertEqual(result['status'], 'NOT_RECOVERED')
            self.assertEqual(jobs.get(job)['status'], 'FAILED')
            self.assertEqual(jobs.get(job)['attempts'], 1)
