"""Bounded local comparison of two image classifiers on one development split."""
import json
import os
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .pipeline import file_hash, inspect_dataset

MAX_FILES = 2000


def optimize(dataset, output, seed=42, max_files=MAX_FILES):
    root = Path(dataset).resolve()
    out = Path(output).resolve()
    if not root.is_dir():
        raise ValueError('dataset must be a directory')
    if type(seed) is not int or not 0 <= seed <= 2**32 - 1:
        raise ValueError('seed must be an integer in the range 0 to 2**32-1')
    if type(max_files) is not int or not 10 <= max_files <= MAX_FILES:
        raise ValueError('max_files must be between 10 and 2000')
    if out == root or root in out.parents or out in root.parents:
        raise ValueError('output and dataset must be separate')
    if out.exists():
        raise FileExistsError('output already exists')
    count = 0
    for _, _, files in os.walk(root, followlinks=False):
        count += len(files)
        if count > max_files:
            raise ValueError('dataset exceeds the file limit')
    records, inspection = inspect_dataset(root)
    if any(i['reason'] == 'conflicting labels for exact duplicate' for i in inspection['issues']):
        raise ValueError('conflicting labels must be resolved before optimization')
    counts = inspection['classes']
    if len(counts) < 2 or min(counts.values(), default=0) < 5:
        raise ValueError('at least two classes with five unique images each are required')
    labels = np.array([r[1] for r in records])
    x = np.stack([r[3] for r in records])
    indices = np.arange(len(records))
    n_validation = max(len(counts), int(np.ceil(len(records) * .2)))
    train_idx, val_idx = train_test_split(indices, test_size=n_validation, random_state=seed, stratify=labels)
    candidates = [
        ('logistic_regression', make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=seed))),
        ('random_forest', RandomForestClassifier(n_estimators=50, max_depth=12, n_jobs=1, random_state=seed)),
    ]
    comparisons = []
    best_model = None
    best_score = -1.0
    selected = None
    with threadpool_limits(limits=1):
        for name, model in candidates:
            start = perf_counter()
            model.fit(x[train_idx], labels[train_idx])
            elapsed = perf_counter() - start
            predictions = model.predict(x[val_idx])
            score = float(f1_score(labels[val_idx], predictions, average='macro', zero_division=0))
            comparisons.append({'name': name, 'validation_macro_f1': score,
                                'validation_accuracy': float(accuracy_score(labels[val_idx], predictions)),
                                'fit_seconds': elapsed})
            if score > best_score:
                best_score, selected, best_model = score, name, model
    report = {'seed': seed, 'selection_metric': 'validation_macro_f1', 'selected': selected,
              'tie_break': 'candidate order', 'candidates': comparisons,
              'train_count': len(train_idx), 'validation_count': len(val_idx),
              'dataset': inspection, 'dataset_hashes': [r[2] for r in records],
              'validation_hashes': [records[i][2] for i in val_idx],
              'resource_limits': {'max_files': max_files, 'candidate_count': len(candidates), 'threads': 1},
              'limitations': ['Validation data is used for model selection and is not an independent test.',
                              'File count is bounded; runtime and memory are not hard limited.',
                              'Near-duplicates and related groups may leak across splits.',
                              'No real-world accuracy, release or safety claim is made.']}
    out.mkdir(parents=True, exist_ok=False)
    joblib.dump(best_model, out / 'model.joblib')
    report['model_sha256'] = file_hash(out / 'model.joblib')
    with (out / 'report.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2)
    return report
