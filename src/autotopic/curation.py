"""Build a reviewed local dataset snapshot without changing source files."""
import json
import shutil
from pathlib import Path
from .pipeline import inspect_dataset, file_hash
from .review import create_manifest
from .review_log import ReviewLog


def decide(dataset, database, project, issue_index, decision, rationale):
    _, report = inspect_dataset(dataset)
    if type(issue_index) is not int or not 0 <= issue_index < len(report['issues']):
        raise ValueError('issue index is out of range; inspect the dataset again')
    issue = dict(report['issues'][issue_index])
    path = Path(dataset) / issue['path']
    issue['sha256'] = file_hash(path)
    issue['dataset'] = str(Path(dataset).resolve())
    return ReviewLog(database).record(project, issue, decision, rationale)


def decide_sample(dataset, database, project, relative_path, decision, rationale):
    """Review an inspected usable sample by path and bind the decision to its hash."""
    root = Path(dataset).resolve()
    records, _ = inspect_dataset(root)
    matches = [(path, digest) for path, _, digest, _ in records
               if str(Path(path).relative_to(root)) == relative_path]
    if len(matches) != 1:
        raise ValueError('sample is not a currently usable inspected image')
    issue = {'path': relative_path, 'reason': 'manual sample review',
             'sha256': matches[0][1], 'dataset': str(root)}
    return ReviewLog(database).record(project, issue, decision, rationale)


def materialize(dataset, output, database, project, source, rights):
    root = Path(dataset).resolve()
    target = Path(output).resolve()
    if target == root or root in target.parents or target in root.parents:
        raise ValueError('output and dataset must be separate')
    if target.exists():
        raise FileExistsError('output already exists')
    records, inspection = inspect_dataset(root)
    log = ReviewLog(database)
    log.store.get(project)  # Reject unknown project IDs before creating output.
    decisions = log.list(project)
    latest = {}
    for entry in decisions:
        issue = entry['issue']
        if issue.get('dataset') == str(root):
            latest[(issue.get('path'), issue.get('sha256'))] = entry['decision']
    # A duplicate with another label is ambiguous: the human must explicitly
    # quarantine the duplicate before its first-seen counterpart can be kept.
    original_hashes = {str(Path(path).relative_to(root)): digest for path, _, digest, _ in records}
    for issue in inspection['issues']:
        if issue['reason'] == 'conflicting labels for exact duplicate':
            digest = file_hash(root / issue['path'])
            if digest != original_hashes.get(issue['original']):
                raise ValueError('dataset changed during inspection; retry')
            if latest.get((issue['path'], digest)) != 'quarantine':
                raise ValueError('conflicting labels require explicit quarantine of the duplicate')
    # Issues are excluded by default. A retain decision cannot make a corrupt
    # or duplicate file safe: only validated unique records can be copied.
    approved = []
    for path, label, digest, _ in records:
        relative = str(Path(path).relative_to(root))
        if latest.get((relative, digest)) not in {'quarantine', 'reopen'}:
            approved.append((Path(path), Path(relative), digest))
    if not approved:
        raise ValueError('no usable records to materialize')
    if not source.strip() or not rights.strip() or rights.strip().lower() in {'unknown', 'none'}:
        raise ValueError('source and known rights statement required')
    target.mkdir(parents=True)
    try:
        for path, relative, digest in approved:
            dest = target / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            with path.open('rb') as src, dest.open('xb') as dst:
                shutil.copyfileobj(src, dst)
            if file_hash(dest) != digest:
                raise ValueError('source changed while copying')
        manifest = create_manifest(target, target.parent / (target.name + '.manifest.json'), source, rights)
    except Exception:
        shutil.rmtree(target)
        raise
    return {'copied': len(approved), 'source_issues': inspection['issues'], 'manifest': manifest}
