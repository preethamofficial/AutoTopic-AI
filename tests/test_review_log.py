import tempfile
import unittest
from pathlib import Path
from autotopic.control import Store
from autotopic.review_log import ReviewLog

class ReviewLogTests(unittest.TestCase):
    def test_decisions_are_persisted_and_reversible(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'state.sqlite'
            project = Store(path).create({'objective':'sort','intended_use':'review','task':'image_classification'})
            issue = {'path':'glass/bad.png','reason':'corrupt'}
            log = ReviewLog(path)
            log.record(project, issue, 'quarantine', 'invalid image')
            log.record(project, issue, 'reopen', 'new evidence')
            decisions = ReviewLog(path).list(project)
            self.assertEqual([d['decision'] for d in decisions], ['quarantine', 'reopen'])
            with self.assertRaises(ValueError):
                log.record(project, issue, 'delete', 'unsafe')
            with self.assertRaises(ValueError):
                log.record(project, issue, 'retain', '')
            self.assertEqual(len(log.list(project)), 2)
