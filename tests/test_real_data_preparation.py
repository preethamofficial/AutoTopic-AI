import hashlib
import importlib.util
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from PIL import Image

spec = importlib.util.spec_from_file_location('prepare_ewaste_sample', Path(__file__).resolve().parents[1] / 'scripts' / 'prepare_ewaste_sample.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class RealDataPreparationTests(unittest.TestCase):
    def test_single_group_selection_and_checksum(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / 'data.zip'
            image_bytes = io.BytesIO()
            Image.new('RGB', (20, 20), 'red').save(image_bytes, format='JPEG')
            with zipfile.ZipFile(archive, 'w') as z:
                for variant in ('aaa', 'bbb'):
                    stem = f'IMG_001_jpg.rf.{variant}'
                    z.writestr(f'train/labels/{stem}.txt', '5 0.5 0.5 0.5 0.5')
                    z.writestr(f'train/images/{stem}.jpg', image_bytes.getvalue())
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            out, manifest = root / 'out', root / 'manifest.json'
            with self.assertRaisesRegex(ValueError, 'expected dataset version'):
                module.prepare(archive, out, manifest)
            self.assertFalse(out.exists())
            with patch.object(module, 'EXPECTED_SHA256', digest):
                self.assertEqual(module.prepare(archive, out, manifest), {'metal': 1})
            self.assertEqual(len(list((out / 'metal').glob('*.png'))), 1)
            with Image.open(next((out / 'metal').glob('*.png'))) as crop:
                self.assertEqual(crop.size, (10, 10))
            with patch.object(module, 'EXPECTED_SHA256', digest), self.assertRaises(FileExistsError):
                module.prepare(archive, out, manifest)
