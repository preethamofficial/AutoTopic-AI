import json
import tempfile
import unittest
from pathlib import Path
from autotopic.acceptance import assess

class AcceptanceTests(unittest.TestCase):
    def test_pass_fail_missing_classes_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            criteria = {'min_macro_f1': .8, 'min_recall': .7, 'min_support': 5, 'classes': ['a', 'b']}
            report = {'confusion_matrix': {'labels': ['a', 'b']}, 'metrics': {'macro avg': {'f1-score': .9}, 'a': {'recall': .8, 'support': 6}, 'b': {'recall': .9, 'support': 8}}}
            c, r, out = root / 'criteria.json', root / 'evaluation.json', root / 'result.json'
            c.write_text(json.dumps(criteria))
            r.write_text(json.dumps(report))
            result = assess(r, c, out)
            self.assertTrue(result['thresholds_met'])
            self.assertFalse(result['release_approved'])
            with self.assertRaises(FileExistsError):
                assess(r, c, out)
            report['metrics']['b']['recall'] = .2
            report['metrics']['a']['support'] = 2
            r.write_text(json.dumps(report))
            result = assess(r, c, root / 'fail.json')
            self.assertFalse(result['thresholds_met'])
            self.assertEqual(len(result['reasons']), 2)
            report['confusion_matrix']['labels'] = ['a']
            r.write_text(json.dumps(report))
            self.assertFalse(assess(r, c, root / 'classes.json')['thresholds_met'])
            criteria['min_macro_f1'] = float('nan')
            c.write_text(json.dumps(criteria))
            with self.assertRaises(ValueError):
                assess(r, c, root / 'invalid.json')
