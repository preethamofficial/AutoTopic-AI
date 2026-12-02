import tempfile
import unittest
from pathlib import Path
from autotopic.control import Store
from autotopic.runner import run_inspection

class RunnerTests(unittest.TestCase):
    def test_success_and_failure_are_persisted(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'state.sqlite'
            store = Store(db)
            spec = {'objective':'sort', 'intended_use':'review', 'task':'image_classification'}
            project = store.create(spec)
            store.transition(project, 'READY', 0)
            dataset = Path(tmp) / 'data'
            dataset.mkdir()
            self.assertEqual(run_inspection(db, project, dataset)['usable_images'], 0)
            self.assertEqual(Store(db).get(project)['state'], 'SUCCEEDED')
            failed = store.create(spec)
            store.transition(failed, 'READY', 0)
            with self.assertRaises(ValueError):
                run_inspection(db, failed, dataset / 'missing')
            self.assertEqual(Store(db).get(failed)['state'], 'FAILED')
