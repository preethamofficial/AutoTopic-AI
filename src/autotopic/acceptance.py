"""Compare an evaluation report with documented thresholds; this is not release approval."""
import json
import math
from pathlib import Path


def _fraction(value, name):
    if type(value) not in (float, int) or not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f'{name} must be a finite number from 0 to 1')
    return float(value)


def assess(report_path, criteria_path, output):
    report_path, criteria_path, output = map(Path, (report_path, criteria_path, output))
    if output.resolve() in {report_path.resolve(), criteria_path.resolve()}:
        raise ValueError('output must differ from input files')
    criteria = json.loads(criteria_path.read_text(encoding='utf-8'))
    report = json.loads(report_path.read_text(encoding='utf-8'))
    expected = {'min_macro_f1', 'min_recall', 'min_support', 'classes'}
    if not isinstance(criteria, dict) or set(criteria) != expected:
        raise ValueError('criteria requires min_macro_f1, min_recall, min_support and classes')
    minimum_f1 = _fraction(criteria['min_macro_f1'], 'min_macro_f1')
    minimum_recall = _fraction(criteria['min_recall'], 'min_recall')
    minimum_support = criteria['min_support']
    classes = criteria['classes']
    if type(minimum_support) is not int or minimum_support < 1:
        raise ValueError('min_support must be a positive integer')
    if not isinstance(classes, list) or not classes or any(not isinstance(c, str) or not c or c in ('accuracy', 'macro avg', 'weighted avg') for c in classes) or len(set(classes)) != len(classes):
        raise ValueError('classes must be unique nonempty class names')
    if not isinstance(report, dict) or not isinstance(report.get('metrics'), dict):
        raise ValueError('evaluation report lacks metrics')
    metrics = report['metrics']
    matrix = report.get('confusion_matrix')
    if not isinstance(matrix, dict) or not isinstance(matrix.get('labels'), list) or any(not isinstance(label, str) for label in matrix['labels']):
        raise ValueError('evaluation report lacks valid class labels')
    observed_classes = set(matrix['labels'])
    reasons = []
    if observed_classes != set(classes):
        reasons.append('evaluation classes do not match criteria')
    try:
        macro_f1 = _fraction(metrics['macro avg']['f1-score'], 'macro F1')
        if macro_f1 < minimum_f1:
            reasons.append('macro F1 below threshold')
        for name in classes:
            recall = _fraction(metrics[name]['recall'], f'{name} recall')
            support = metrics[name]['support']
            if type(support) not in (int, float) or not math.isfinite(support) or support < 0 or not float(support).is_integer():
                raise ValueError('invalid support')
            if recall < minimum_recall:
                reasons.append(f'{name} recall below threshold')
            if support < minimum_support:
                reasons.append(f'{name} support below threshold')
    except (KeyError, TypeError):
        raise ValueError('evaluation report is missing required metrics') from None
    result = {'thresholds_met': not reasons, 'reasons': reasons, 'criteria': criteria,
              'release_approved': False,
              'limitations': ['Threshold checks alone do not establish independent provenance, representativeness, absence of near-duplicate leakage, calibration or safety.',
                              'Store criteria before evaluating; this command cannot prove when criteria were chosen.']}
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2)
    return result
