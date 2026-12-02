import tempfile
import unittest
from pathlib import Path
from PIL import Image
from autotopic.control import Store
from autotopic.curation import decide, materialize
from autotopic.review import verify_manifest

class CurationTests(unittest.TestCase):
    def test_review_and_snapshot_preserve_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'source'
            (root / 'glass').mkdir(parents=True)
            image = root / 'glass' / 'image.png'
            Image.new('RGB', (8, 8), 'red').save(image)
            (root / 'glass' / 'bad.png').write_bytes(b'not an image')
            db = Path(tmp) / 'state.sqlite'
            project = Store(db).create({'objective':'sort', 'intended_use':'review', 'task':'image_classification'})
            decide(root, db, project, 0, 'quarantine', 'invalid image')
            output = Path(tmp) / 'clean'
            result = materialize(root, output, db, project, 'local', 'owner permission')
            self.assertEqual(result['copied'], 1)
            self.assertFalse((output / 'glass' / 'bad.png').exists())
            self.assertTrue((root / 'glass' / 'bad.png').exists())
            self.assertTrue(verify_manifest(output, Path(tmp) / 'clean.manifest.json')['matches'])
            with self.assertRaises(FileExistsError):
                materialize(root, output, db, project, 'local', 'owner permission')

    def test_unknown_project_does_not_create_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'source'
            (root / 'glass').mkdir(parents=True)
            Image.new('RGB', (8, 8), 'red').save(root / 'glass' / 'image.png')
            output = Path(tmp) / 'output'
            with self.assertRaisesRegex(ValueError, 'project not found'):
                materialize(root, output, Path(tmp) / 'state.sqlite', 'missing', 'local', 'owner permission')
            self.assertFalse(output.exists())
