import tempfile
import unittest
from pathlib import Path
from PIL import Image
from autotopic.pipeline import inspect_dataset, train

class LabelConflictTests(unittest.TestCase):
    def test_conflicting_duplicate_blocks_training_without_modifying_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'data'
            for label in ('glass', 'plastic'):
                (root / label).mkdir(parents=True)
                for i in range(5):
                    Image.new('RGB', (8, 8), (i * 20, 20 if label == 'glass' else 100, 10)).save(root / label / f'{i}.png')
            original = (root / 'glass' / '0.png').read_bytes()
            (root / 'plastic' / 'conflict.png').write_bytes(original)
            _, report = inspect_dataset(root)
            self.assertIn('conflicting labels for exact duplicate', [i['reason'] for i in report['issues']])
            with self.assertRaisesRegex(ValueError, 'conflicting labels'):
                train(root, Path(tmp) / 'out')
            self.assertEqual((root / 'plastic' / 'conflict.png').read_bytes(), original)
            self.assertFalse((Path(tmp) / 'out').exists())
