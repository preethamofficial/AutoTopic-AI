import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image
from autotopic.pipeline import inspect_dataset, train, predict


class PipelineTest(unittest.TestCase):
    def test_train_predict_and_duplicate_handling(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "data"
            for label, base in [("paper", (220, 220, 210)), ("plastic", (20, 30, 210))]:
                folder = root / label
                folder.mkdir(parents=True)
                for n in range(10):
                    array = np.full((20, 20, 3), base, dtype=np.uint8)
                    array[n, n] = (n, 100, 120)
                    Image.fromarray(array).save(folder / f"{n}.png")
            (root / "paper" / "duplicate.png").write_bytes((root / "paper" / "0.png").read_bytes())
            (root / "paper" / "broken.png").write_bytes(b"not an image")
            records, inspection = inspect_dataset(root)
            self.assertEqual(len(records), 20)
            self.assertEqual(len(inspection["issues"]), 2)
            out = Path(tmp) / "out"
            report = train(root, out)
            self.assertEqual(report["train_count"] + report["test_count"], 20)
            self.assertEqual(predict(out / "model.joblib", root / "paper" / "1.png")["prediction"], "paper")
            self.assertTrue((out / "report.json").exists())

    def test_insufficient_data_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                train(tmp, Path(tmp) / "out")

if __name__ == "__main__":
    unittest.main()
