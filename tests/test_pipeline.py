import json
import csv
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image
from autotopic.pipeline import inspect_dataset, train, predict, evaluate
from autotopic.acceptance import assess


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
            groups = Path(tmp) / "groups.csv"
            with groups.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["path", "group"])
                for path, label, digest, _ in records:
                    relative = Path(path).relative_to(root).as_posix()
                    writer.writerow([relative, label + "-" + str(int(Path(path).stem) // 2)])
            grouped = train(root, Path(tmp) / "grouped", groups_file=groups)
            self.assertTrue(grouped["split"]["grouped"])
            by_hash = {digest: label + "-" + str(int(Path(path).stem) // 2) for path, label, digest, _ in records}
            validation_groups = {by_hash[h] for h in grouped["test_hashes"]}
            remaining_groups = {by_hash[h] for h in grouped["dataset_hashes"] if h not in grouped["test_hashes"]}
            self.assertFalse(validation_groups & remaining_groups)


    def test_separate_evaluation_rejects_overlap_and_wrong_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "train"
            test = Path(tmp) / "test"
            for dataset, offset in [(root, 0), (test, 30)]:
                for label, base in [("paper", (200, 200, 100)), ("plastic", (20, 30, 210))]:
                    folder = dataset / label
                    folder.mkdir(parents=True)
                    for n in range(6):
                        array = np.full((20, 20, 3), base, dtype=np.uint8)
                        array[n, n] = (n + offset, 100, 120)
                        Image.fromarray(array).save(folder / f"{n}.png")
            out = Path(tmp) / "out"
            train(root, out)
            result = evaluate(out / "model.joblib", out / "report.json", test, Path(tmp) / "eval.json")
            self.assertEqual(result["count"], 12)
            criteria = Path(tmp) / "criteria.json"
            criteria.write_text(json.dumps({"min_macro_f1": 0.0, "min_recall": 0.0, "min_support": 1, "classes": ["paper", "plastic"]}))
            self.assertTrue(assess(Path(tmp) / "eval.json", criteria, Path(tmp) / "assessment.json")["thresholds_met"])
            with self.assertRaises(ValueError):
                evaluate(out / "model.joblib", out / "report.json", root, Path(tmp) / "overlap.json")
            (test / "paper" / "0.png").write_bytes((root / "paper" / "0.png").read_bytes())
            with self.assertRaisesRegex(ValueError, "overlaps"):
                evaluate(out / "model.joblib", out / "report.json", test, Path(tmp) / "overlap.json")
            fake = Path(tmp) / "fake.joblib"
            fake.write_bytes(b"not a model")
            with self.assertRaisesRegex(ValueError, "does not match"):
                evaluate(fake, out / "report.json", test, Path(tmp) / "bad.json")

    def test_insufficient_data_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                train(tmp, Path(tmp) / "out")

if __name__ == "__main__":
    unittest.main()
