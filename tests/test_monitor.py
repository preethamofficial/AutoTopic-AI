import tempfile
import unittest
from pathlib import Path
from autotopic.control import Store
from autotopic.plans import PlanStore
from autotopic.jobs import InspectionJobs
from autotopic.monitor import Monitor

class MonitorTests(unittest.TestCase):
    def test_incident_detected_once_and_resolved_when_condition_clears(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'state.sqlite'
            data = Path(tmp) / 'data'
            data.mkdir()
            project = Store(db).create({'objective':'sort','intended_use':'review','task':'image_classification'})
            PlanStore(db).save(project, {'steps':['inspect'], 'max_attempts':2})
            jobs = InspectionJobs(db)
            job = jobs.create(project, data)
            with jobs.store.connect() as conn:
                conn.execute("UPDATE inspection_jobs SET status='RUNNING',lease_until='2000-01-01T00:00:00+00:00' WHERE id=?", (job,))
            monitor = Monitor(db)
            self.assertEqual(monitor.scan(), {'opened':1,'resolved':0,'open':1})
            self.assertEqual(monitor.scan(), {'opened':0,'resolved':0,'open':1})
            self.assertEqual(monitor.list('OPEN')[0]['code'], 'LEASE_EXPIRED')
            jobs.run(job)
            self.assertEqual(monitor.scan(), {'opened':0,'resolved':1,'open':0})
            self.assertEqual(len(Monitor(db).list('RESOLVED')), 1)
            with self.assertRaises(ValueError):
                monitor.list('invalid')

    def test_failed_job_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'state.sqlite'
            data = Path(tmp) / 'data'
            data.mkdir()
            project = Store(db).create({'objective':'sort','intended_use':'review','task':'image_classification'})
            PlanStore(db).save(project, {'steps':['inspect'], 'max_attempts':1})
            jobs = InspectionJobs(db)
            job = jobs.create(project, data)
            data.rmdir()
            self.assertEqual(jobs.run(job)['status'], 'FAILED')
            monitor = Monitor(db)
            monitor.scan()
            self.assertEqual(monitor.list('OPEN')[0]['code'], 'JOB_FAILED')
