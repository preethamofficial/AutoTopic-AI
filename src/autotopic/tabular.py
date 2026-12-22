"""Local CSV classification and regression baselines; artifacts must be trusted."""
import csv
import hashlib
import json
import math
from pathlib import Path

import joblib
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, mean_absolute_error, mean_squared_error, precision_recall_fscore_support, r2_score
from sklearn.model_selection import GroupShuffleSplit, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits

MAX_ROWS = 10000
MAX_BYTES = 10 * 1024 * 1024
MAX_COLUMNS = 100


def read_csv(path, target):
    path = Path(path)
    if path.stat().st_size > MAX_BYTES:
        raise ValueError('CSV exceeds 10 MiB limit')
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        names = reader.fieldnames
        if not names or len(names) < 2 or len(names) > MAX_COLUMNS or any(not n or n != n.strip() for n in names) or len(set(names)) != len(names):
            raise ValueError('CSV requires unique nonempty headers and at most 100 columns')
        if target not in names:
            raise ValueError('target column not found')
        features = [name for name in names if name != target]
        rows, targets = [], []
        for row in reader:
            if None in row or any(row[name] is None for name in names):
                raise ValueError('CSV row has the wrong number of columns')
            if not row[target].strip():
                raise ValueError('target values must not be empty')
            rows.append([row[name].strip() for name in features])
            targets.append(row[target].strip())
            if len(rows) > MAX_ROWS:
                raise ValueError('CSV exceeds 10000 rows')
    if len(rows) < 10:
        raise ValueError('at least 10 rows are required')
    return features, rows, targets


def signature(row):
    return hashlib.sha256(json.dumps(row, ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest()


def _target_values(values, task):
    if task == 'classification':
        return np.array(values)
    if task != 'regression':
        raise ValueError('task must be classification or regression')
    try:
        result = np.array([float(value) for value in values])
    except ValueError:
        raise ValueError('regression target must be numeric') from None
    if not np.isfinite(result).all():
        raise ValueError('regression target must be finite')
    return result


def _schema(rows, train_idx):
    types = []
    for column in range(len(rows[0])):
        present = [rows[i][column] for i in train_idx if rows[i][column]]
        if not present:
            raise ValueError('each feature needs a nonempty training value')
        try:
            numbers = [float(value) for value in present]
        except ValueError:
            types.append('categorical')
        else:
            if not all(math.isfinite(value) for value in numbers):
                raise ValueError('numeric features must be finite')
            types.append('numeric')
    for column, kind in enumerate(types):
        if kind == 'categorical' and len({rows[i][column] for i in train_idx}) > 200:
            raise ValueError('categorical feature exceeds 200 distinct training values')
    return types


def _convert(rows, schema):
    output = np.empty((len(rows), len(schema)), dtype=object)
    for i, row in enumerate(rows):
        for j, (value, kind) in enumerate(zip(row, schema)):
            if kind == 'numeric':
                if not value:
                    output[i, j] = np.nan
                else:
                    try:
                        number = float(value)
                    except ValueError:
                        raise ValueError('numeric feature contains a nonnumeric value') from None
                    if not math.isfinite(number):
                        raise ValueError('numeric features must be finite')
                    output[i, j] = number
            else:
                output[i, j] = 'value:' + value if value else 'missing:'
    return output


def _metrics(task, actual, prediction):
    if task == 'classification':
        labels = sorted(set(actual))
        precision, recall, f1, support = precision_recall_fscore_support(actual, prediction, labels=labels, zero_division=0)
        return {'accuracy': float(accuracy_score(actual, prediction)),
                'macro_f1': float(f1_score(actual, prediction, average='macro', zero_division=0)),
                'per_class': {label: {'precision': float(precision[i]), 'recall': float(recall[i]), 'f1': float(f1[i]), 'support': int(support[i])} for i, label in enumerate(labels)},
                'confusion_matrix': {'labels': labels, 'values': confusion_matrix(actual, prediction, labels=labels).tolist()}}
    return {'mae': float(mean_absolute_error(actual, prediction)), 'rmse': float(np.sqrt(mean_squared_error(actual, prediction))), 'r2': float(r2_score(actual, prediction)) if len(actual) >= 2 else None}


def train_csv(dataset, output, target, task, seed=42):
    root, out = Path(dataset).resolve(), Path(output).resolve()
    if out == root or root in out.parents or out in root.parents:
        raise ValueError('output must be separate from the source CSV')
    if out.exists():
        raise FileExistsError('output already exists')
    if type(seed) is not int or not 0 <= seed <= 2**32-1:
        raise ValueError('invalid seed')
    features, rows, target_strings = read_csv(root, target)
    y = _target_values(target_strings, task)
    groups = np.array([signature(row) for row in rows])
    if len(set(groups)) < 5:
        raise ValueError('at least five distinct feature rows are required')
    indices = np.arange(len(rows))
    if task == 'classification':
        classes = set(y)
        if len(classes) < 2 or any(len(set(groups[y == label])) < 5 for label in classes):
            raise ValueError('at least two classes and five distinct feature groups per class are required')
        splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
        valid = ((a, b) for a, b in splitter.split(indices, y, groups) if set(y[a]) == classes and set(y[b]) == classes)
        try:
            train_idx, val_idx = next(valid)
        except StopIteration:
            raise ValueError('could not construct a group-safe split with all classes') from None
        estimator = LogisticRegression(max_iter=1000, random_state=seed)
    else:
        train_idx, val_idx = next(GroupShuffleSplit(n_splits=1, test_size=.2, random_state=seed).split(indices, y, groups))
        if len(val_idx) < 2:
            raise ValueError('validation split requires at least two rows')
        estimator = RandomForestRegressor(n_estimators=100, max_depth=12, n_jobs=1, random_state=seed)
    schema = _schema(rows, train_idx)
    x = _convert(rows, schema)
    numeric = [i for i, kind in enumerate(schema) if kind == 'numeric']
    categorical = [i for i, kind in enumerate(schema) if kind == 'categorical']
    transformers = []
    if numeric:
        transformers.append(('numeric', Pipeline([('impute', SimpleImputer(strategy='median')), ('scale', StandardScaler())]), numeric))
    if categorical:
        transformers.append(('categorical', OneHotEncoder(handle_unknown='ignore'), categorical))
    model = Pipeline([('features', ColumnTransformer(transformers)), ('estimator', estimator)])
    with threadpool_limits(limits=1):
        model.fit(x[train_idx], y[train_idx])
        prediction = model.predict(x[val_idx])
    report = {'task': task, 'target': target, 'features': features, 'schema': schema, 'seed': seed,
              'train_count': len(train_idx), 'validation_count': len(val_idx),
              'validation_metrics': _metrics(task, y[val_idx], prediction),
              'train_group_hashes': sorted(set(groups[train_idx])), 'validation_group_hashes': sorted(set(groups[val_idx])),
              'limitations': ['Validation is a development split, not independent acceptance.', 'Exact stripped-text feature rows are grouped; numeric formatting differences, related or near-duplicate rows can still leak.', 'User must verify data rights, suitability and sensitive-data handling.']}
    bundle = {'model': model, 'task': task, 'target': target, 'features': features, 'schema': schema, 'source_hashes': sorted(set(groups)), 'classes': sorted(set(target_strings)) if task == 'classification' else None}
    out.mkdir(parents=True, exist_ok=False)
    joblib.dump(bundle, out / 'model.joblib')
    with (out / 'report.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    return report


def evaluate_csv(model_path, dataset, output):
    """Evaluate a trusted bundle; exact feature overlap blocks evaluation."""
    model_path, dataset, output = Path(model_path).resolve(), Path(dataset).resolve(), Path(output).resolve()
    if output in {model_path, dataset}:
        raise ValueError('output must differ from input files')
    if output.exists():
        raise FileExistsError('output already exists')
    bundle = joblib.load(model_path)
    features, rows, targets = read_csv(dataset, bundle['target'])
    if features != bundle['features']:
        raise ValueError('evaluation feature headers must match training order')
    if set(bundle['source_hashes']) & {signature(row) for row in rows}:
        raise ValueError('evaluation features overlap training data exactly')
    y = _target_values(targets, bundle['task'])
    if bundle['task'] == 'classification' and set(targets) != set(bundle['classes']):
        raise ValueError('evaluation classes must match all training classes')
    predictions = bundle['model'].predict(_convert(rows, bundle['schema']))
    result = {'task': bundle['task'], 'count': len(rows), 'metrics': _metrics(bundle['task'], y, predictions),
              'limitations': ['Source independence and representativeness are not verified.', 'Exact stripped-text comparison cannot identify numeric formatting differences, related or near-duplicate rows.', 'No release approval is implied.']}
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
    return result


def predict_row(model_path, row):
    bundle = joblib.load(model_path)
    if not isinstance(row, dict) or set(row) != set(bundle['features']):
        raise ValueError('input keys must match the model features')
    values = []
    for name in bundle['features']:
        value = row[name]
        if value is None:
            values.append('')
        elif isinstance(value, (str, int, float)) and not isinstance(value, bool):
            values.append(str(value).strip())
        else:
            raise ValueError('feature values must be strings, numbers or null')
    prediction = bundle['model'].predict(_convert([values], bundle['schema']))[0]
    return {'prediction': str(prediction) if bundle['task'] == 'classification' else float(prediction), 'warning': 'Model artifacts must be trusted; predictions are not automatically validated for deployment.'}
