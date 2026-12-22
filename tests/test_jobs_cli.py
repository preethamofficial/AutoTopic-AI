import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

class JobCLITests(unittest.TestCase):
    def test_cli_job_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / 'state.sqlite')
            data = Path(tmp) / 'images'
            data.mkdir()
            def call(*args):
                result = subprocess.run([sys.executable, '-m', 'autotopic.cli', *map(str, args)], text=True, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
                return json.loads(result.stdout)
            project = call('project-create', db, '--objective', 'sort', '--intended-use', 'review')['id']
            call('plan-create', db, project, '--max-attempts', '2')
            job = call('job-create', db, project, data)['job_id']
            self.assertEqual(call('job-run', db, job)['status'], 'SUCCEEDED')
            self.assertEqual(call('job-show', db, job)['result']['usable_images'], 0)
