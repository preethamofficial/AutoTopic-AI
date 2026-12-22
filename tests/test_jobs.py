import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from autotopic.control import Store
from autotopic.plans import PlanStore
from autotopic.jobs import InspectionJobs

class InspectionJobsTests(unittest.TestCase):
    def setup_job(self, tmp, attempts=2):
        db = Path(tmp) / 'state.sqlite'
        dataset = Path(tmp) / 'data'
        dataset.mkdir()
        project = Store(db).create({'objective':'sort', 'intended_use':'review', 'task':'image_classification'})
        PlanStore(db).save(project, {'steps':['inspect'], 'max_attempts':attempts})
        jobs = InspectionJobs(db)
        return db, dataset, jobs, jobs.create(project, dataset)

    def test_success_persists_across_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            db, _, jobs, job = self.setup_job(tmp)
            self.assertEqual(jobs.run(job)['status'], 'SUCCEEDED')
            self.assertEqual(InspectionJobs(db).get(job)['result']['usable_images'], 0)
            with self.assertRaises(ValueError):
                jobs.run(job)

    def test_retry_limit_and_expired_lease(self):
        with tempfile.TemporaryDirectory() as tmp:
            db, _, jobs, job = self.setup_job(tmp)
            with patch('autotopic.jobs.inspect_dataset', side_effect=OSError('unavailable')):
                self.assertEqual(jobs.run(job)['status'], 'QUEUED')
                self.assertEqual(jobs.run(job)['status'], 'FAILED')
                self.assertEqual(jobs.get(job)['attempts'], 2)
        with tempfile.TemporaryDirectory() as tmp:
            db, _, jobs, job = self.setup_job(tmp)
            with jobs.store.connect() as conn:
                conn.execute("UPDATE inspection_jobs SET status='RUNNING', attempts=1, lease_token='old', lease_until='2000-01-01T00:00:00+00:00' WHERE id=?", (job,))
            self.assertEqual(jobs.run(job)['status'], 'SUCCEEDED')
            self.assertEqual(jobs.get(job)['attempts'], 2)

    def test_cancellation_discards_late_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, jobs, job = self.setup_job(tmp)
            def cancel_during_read(_):
                jobs.cancel(job)
                return [], {'usable_images': 1}
            with patch('autotopic.jobs.inspect_dataset', side_effect=cancel_during_read):
                result = jobs.run(job)
            self.assertEqual(result['status'], 'CANCELLED')
            self.assertIsNone(result['result'])
            with self.assertRaises(ValueError):
                jobs.run(job)
