"""Development splits, optionally keeping user-declared related samples together."""
import csv
from pathlib import Path, PurePosixPath
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold, train_test_split


def split_indices(root, records, seed=42, groups_file=None):
    labels = np.array([record[1] for record in records])
    indices = np.arange(len(records))
    classes = set(labels)
    if groups_file is None:
        n_validation = max(len(classes), int(np.ceil(len(records) * 0.2)))
        train, validation = train_test_split(indices, test_size=n_validation, random_state=seed, stratify=labels)
        return train, validation, {'method': 'stratified_random', 'grouped': False}
    root = Path(root).resolve()
    paths = [Path(row[0]).resolve().relative_to(root).as_posix() for row in records]
    assigned = {}
    with Path(groups_file).open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ['path', 'group']:
            raise ValueError('group file must have exactly path,group headers')
        for row in reader:
            if None in row or row['path'] is None or row['group'] is None:
                raise ValueError('invalid group row')
            path, group = row['path'], row['group'].strip()
            posix = PurePosixPath(path)
            if not path or '\\' in path or posix.is_absolute() or '..' in posix.parts or path != posix.as_posix() or not group:
                raise ValueError('invalid group path or group name')
            if path in assigned:
                raise ValueError('duplicate path in group file')
            assigned[path] = group
    if set(assigned) != set(paths):
        raise ValueError('group file must contain exactly all usable dataset paths')
    groups = np.array([assigned[path] for path in paths])
    if len(set(groups)) < 5:
        raise ValueError('at least five distinct groups are required')
    for label in classes:
        if len(set(groups[labels == label])) < 5:
            raise ValueError('at least five distinct groups per class are required')
    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
    for train, validation in splitter.split(indices, labels, groups):
        if set(labels[train]) == classes and set(labels[validation]) == classes:
            return train, validation, {'method': 'stratified_group_5fold', 'grouped': True}
    raise ValueError('could not construct a grouped split containing every class')
