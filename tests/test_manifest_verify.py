import tempfile
import unittest
from pathlib import Path
from PIL import Image
from autotopic.review import create_manifest, verify_manifest

class ManifestVerificationTests(unittest.TestCase):
    def test_changes_are_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'data'
            (root / 'glass').mkdir(parents=True)
            image = root / 'glass' / 'item.png'
            Image.new('RGB', (8, 8), 'red').save(image)
            manifest = Path(tmp) / 'manifest.json'
            create_manifest(root, manifest, 'local collection', 'owner permission')
            self.assertTrue(verify_manifest(root, manifest)['matches'])
            Image.new('RGB', (8, 8), 'blue').save(image)
            self.assertFalse(verify_manifest(root, manifest)['matches'])
