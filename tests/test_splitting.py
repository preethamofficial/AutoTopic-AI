import csv
import tempfile
import unittest
from pathlib import Path
from autotopic.splitting import split_indices

class GroupedSplitTests(unittest.TestCase):
    def test_groups_are_disjoint_and_invalid_mappings_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'data'
            records, mapping = [], []
            for label in ('a', 'b'):
                for group in range(10):
                    for variant in range(2):
                        path = root / label / f'{group}_{variant}.png'
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.touch()
                        records.append((str(path), label, str(path), None))
                        mapping.append((path.relative_to(root).as_posix(), f'{label}-{group}'))
            groups = Path(tmp) / 'groups.csv'
            with groups.open('w', newline='', encoding='utf-8') as stream:
                writer = csv.writer(stream)
                writer.writerow(['path', 'group'])
                writer.writerows(mapping)
            train, validation, info = split_indices(root, records, 42, groups)
            self.assertTrue(info['grouped'])
            self.assertFalse({mapping[i][1] for i in train} & {mapping[i][1] for i in validation})
            self.assertEqual({records[i][1] for i in validation}, {'a', 'b'})
            with groups.open('a', encoding='utf-8') as stream:
                stream.write('a/0_0.png,another\n')
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                split_indices(root, records, 42, groups)
