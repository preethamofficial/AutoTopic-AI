import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image
from autotopic.optimization import optimize
from autotopic.pipeline import predict

class OptimizationTests(unittest.TestCase):
    def test_comparison_prediction_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'data'
            for label, color in [('glass', (200, 40, 30)), ('paper', (20, 50, 200))]:
                folder = root / label
                folder.mkdir(parents=True)
                for i in range(8):
                    arr = np.full((12, 12, 3), color, dtype=np.uint8)
                    arr[i, i] = (i, 130, 90)
                    Image.fromarray(arr).save(folder / f'{i}.png')
            output = Path(tmp) / 'run'
            result = optimize(root, output, seed=42)
            self.assertEqual(len(result['candidates']), 2)
            self.assertEqual(result['train_count'] + result['validation_count'], 16)
            self.assertEqual(len(result['dataset_hashes']), 16)
            self.assertIn(predict(output / 'model.joblib', root / 'glass' / '0.png')['prediction'], ('glass', 'paper'))
            self.assertEqual(json.loads((output / 'report.json').read_text())['selected'], result['selected'])
            with self.assertRaises(FileExistsError):
                optimize(root, output)
            with self.assertRaisesRegex(ValueError, 'file limit'):
                optimize(root, Path(tmp) / 'limited', max_files=10)
            with self.assertRaisesRegex(ValueError, 'separate'):
                optimize(root, root / 'output')

    def test_cli_help_exposes_optimization(self):
        result = subprocess.run([sys.executable, '-m', 'autotopic.cli', 'optimize', '--help'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('--max-files', result.stdout)
