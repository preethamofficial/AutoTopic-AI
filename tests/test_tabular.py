import csv
import tempfile
import unittest
from pathlib import Path
from autotopic.tabular import train_csv, evaluate_csv, predict_row

class TabularTests(unittest.TestCase):
    def make_data(self, path, task, start=0, count=60):
        with path.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['amount', 'category', 'target'])
            for i in range(start, start + count):
                target = ('high' if i % 2 else 'low') if task == 'classification' else i * 1.5
                writer.writerow([i, 'a' if i % 2 else 'b', target])

    def test_classification_train_predict_evaluate_and_overlap_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            train, test, output = root / 'train.csv', root / 'test.csv', root / 'run'
            self.make_data(train, 'classification')
            self.make_data(test, 'classification', 100, 20)
            report = train_csv(train, output, 'target', 'classification')
            self.assertEqual(report['train_count'] + report['validation_count'], 60)
            self.assertEqual(report['schema'], ['numeric', 'categorical'])
            self.assertFalse(set(report['train_group_hashes']) & set(report['validation_group_hashes']))
            prediction = predict_row(output / 'model.joblib', {'amount': 101, 'category':'unknown'})
            self.assertIn(prediction['prediction'], ['high', 'low'])
            result = evaluate_csv(output / 'model.joblib', test, root / 'eval.json')
            self.assertEqual(result['count'], 20)
            self.assertIn('macro_f1', result['metrics'])
            self.assertEqual(set(result['metrics']['per_class']), {'high', 'low'})
            with self.assertRaisesRegex(ValueError, 'overlap'):
                evaluate_csv(output / 'model.joblib', train, root / 'overlap.json')
            with self.assertRaises(FileExistsError):
                train_csv(train, output, 'target', 'classification')
            with self.assertRaises(ValueError):
                predict_row(output / 'model.joblib', {'amount':'bad', 'category':'a'})

    def test_regression_train_and_evaluate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            train, test = root / 'train.csv', root / 'test.csv'
            self.make_data(train, 'regression')
            self.make_data(test, 'regression', 100, 20)
            result = train_csv(train, root / 'run', 'target', 'regression')
            self.assertIn('mae', result['validation_metrics'])
            result = evaluate_csv(root / 'run' / 'model.joblib', test, root / 'evaluation.json')
            self.assertEqual(result['task'], 'regression')
            self.assertIsInstance(predict_row(root / 'run' / 'model.joblib', {'amount':45, 'category':'a'})['prediction'], float)

    def test_invalid_schema_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'data.csv'
            source.write_text('a,a,target\n1,2,3\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'headers'):
                train_csv(source, root / 'out', 'target', 'regression')
