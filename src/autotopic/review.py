"""Non-destructive inspection manifest for local image data."""
import hashlib
import json
from pathlib import Path
from .pipeline import inspect_dataset


def create_manifest(dataset, output, source, license_name):
    if not source.strip() or not license_name.strip() or license_name.strip().lower() in {"unknown", "none"}:
        raise ValueError("a source and known license or rights statement are required")
    root = Path(dataset).resolve()
    output = Path(output).resolve()
    if output == root or root in output.parents:
        raise ValueError("manifest must be stored outside the source dataset")
    records, report = inspect_dataset(root)
    samples = [{"path": str(Path(path).relative_to(root)), "label": label, "sha256": digest}
               for path, label, digest, _ in records]
    fingerprint = hashlib.sha256(json.dumps(samples, sort_keys=True).encode()).hexdigest()
    manifest = {"schema_version": 1, "source": source, "rights_statement": license_name,
                "fingerprint": fingerprint, "samples": samples, "inspection": report,
                "notice": "Rights statement is user supplied and has not been verified."}
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(manifest, stream, indent=2)
    return manifest
