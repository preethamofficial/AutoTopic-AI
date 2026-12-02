"""An offline baseline; reports must not be treated as production validation."""
import hashlib
import json
import warnings
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
from PIL import Image, UnidentifiedImageError
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

Image.MAX_IMAGE_PIXELS = 40_000_000
FORMATS = {"JPEG", "PNG", "WEBP", "BMP", "TIFF"}
MAX_FILE_BYTES = 50 * 1024 * 1024


def file_hash(path):
    digest = hashlib.sha256()
    size = 0
    with Path(path).open("rb") as stream:
        while block := stream.read(1024 * 1024):
            size += len(block)
            if size > MAX_FILE_BYTES:
                raise ValueError("file exceeds 50 MiB limit")
            digest.update(block)
    return digest.hexdigest()


def features(path):
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(path) as image:
            if image.format not in FORMATS:
                raise ValueError("unsupported image format")
            image.load()
            image = image.convert("RGB").resize((64, 64))
            pixels = np.asarray(image, dtype=np.uint8)
    # Color distribution and spatial averages: cheap and fully offline.
    hist = [np.histogram(pixels[:, :, c], bins=16, range=(0, 256), density=True)[0] for c in range(3)]
    spatial = np.asarray(Image.fromarray(pixels).resize((4, 4)), dtype=np.float32).flatten() / 255
    return np.concatenate([*hist, spatial])


def inspect_dataset(root):
    root = Path(root)
    if not root.is_dir():
        raise ValueError("dataset must be a directory containing one folder per class")
    records, issues, hashes = [], [], {}
    for folder in sorted(root.iterdir()):
        if not folder.is_dir() or folder.is_symlink():
            continue
        for path in sorted(folder.rglob("*")):
            if not path.is_file() or path.is_symlink():
                continue
            try:
                digest = file_hash(path)
                vector = features(path)
            except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
                issues.append({"path": str(path.relative_to(root)), "reason": str(exc)})
                continue
            if digest in hashes:
                original, original_label = hashes[digest]
                reason = "conflicting labels for exact duplicate" if original_label != folder.name else "exact duplicate"
                issues.append({"path": str(path.relative_to(root)), "reason": reason, "original": original})
                continue
            hashes[digest] = (str(path.relative_to(root)), folder.name)
            records.append((str(path), folder.name, digest, vector))
    counts = dict(sorted(Counter(row[1] for row in records).items()))
    return records, {"classes": counts, "usable_images": len(records), "issues": issues,
                     "note": "Duplicates and invalid files are excluded in memory; source files are never modified."}


def train(root, output, seed=42):
    records, inspection = inspect_dataset(root)
    if any(issue["reason"] == "conflicting labels for exact duplicate" for issue in inspection["issues"]):
        raise ValueError("dataset has exact duplicates with conflicting labels; resolve before training")
    counts = inspection["classes"]
    if len(counts) < 2 or min(counts.values(), default=0) < 5:
        raise ValueError("at least two classes with five unique valid images each are required")
    labels = np.array([r[1] for r in records])
    x = np.stack([r[3] for r in records])
    indices = np.arange(len(records))
    # Reserve a stratified holdout before fitting. It is not an independently sourced test set.
    n_test = max(len(counts), int(np.ceil(len(records) * 0.2)))
    train_idx, test_idx = train_test_split(indices, test_size=n_test, random_state=seed, stratify=labels)
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=seed))
    model.fit(x[train_idx], labels[train_idx])
    predictions = model.predict(x[test_idx])
    classes = list(model.classes_)
    report = {"seed": seed, "dataset": inspection, "train_count": len(train_idx), "test_count": len(test_idx),
              "accuracy": float(accuracy_score(labels[test_idx], predictions)),
              "metrics": classification_report(labels[test_idx], predictions, labels=classes, output_dict=True, zero_division=0),
              "confusion_matrix": {"labels": classes, "values": confusion_matrix(labels[test_idx], predictions, labels=classes).tolist()},
              "test_hashes": [records[i][2] for i in test_idx],
              "dataset_hashes": [r[2] for r in records],
              "limitations": ["Random holdout is not an independent real-world evaluation.", "Exact duplicates only; near duplicates and related groups may leak.", "Color baseline is not validated for safety-critical decisions."]}
    output = Path(output).resolve()
    root = Path(root).resolve()
    if output == root or root in output.parents:
        raise ValueError("output must be outside the source dataset")
    if (output / "model.joblib").exists() or (output / "report.json").exists():
        raise ValueError("output already contains a model or report; choose a new directory")
    output.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, output / "model.joblib")
    report["model_sha256"] = file_hash(output / "model.joblib")
    (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def predict(model_path, image_path):
    # joblib is pickle-based: only load artifacts from a trusted source.
    model = joblib.load(model_path)
    probabilities = model.predict_proba(features(image_path).reshape(1, -1))[0]
    ranked = sorted(zip(model.classes_, probabilities), key=lambda item: item[1], reverse=True)
    return {"prediction": str(ranked[0][0]), "scores": {str(k): float(v) for k, v in ranked},
            "warning": "Scores are uncalibrated; unknown inputs are not detected."}


def evaluate(model_path, training_report, dataset, output):
    """Evaluate on a separately provided dataset, rejecting exact overlap.

    The caller must ensure model and report are a matching trusted pair and that
    the dataset is truly independent in origin. Exact hashes cannot prove this.
    """
    report = json.loads(Path(training_report).read_text(encoding="utf-8"))
    if not isinstance(report.get("dataset_hashes"), list) or not report["dataset_hashes"]:
        raise ValueError("training report lacks dataset hashes; retrain with this version")
    if not report.get("model_sha256") or file_hash(model_path) != report["model_sha256"]:
        raise ValueError("model does not match the training report")
    records, inspection = inspect_dataset(dataset)
    if not records or inspection["issues"]:
        raise ValueError("evaluation data is empty or has inspection issues; resolve them first")
    overlap = set(report["dataset_hashes"]) & {r[2] for r in records}
    if overlap:
        raise ValueError(f"evaluation data overlaps training dataset by {len(overlap)} exact file(s)")
    # joblib artifacts must be trusted; loading them can execute arbitrary code.
    model = joblib.load(model_path)
    classes = [str(c) for c in model.classes_]
    labels = [r[1] for r in records]
    if set(labels) != set(classes):
        raise ValueError("evaluation labels must match all model classes exactly")
    predictions = model.predict(np.stack([r[3] for r in records]))
    result = {"dataset": inspection, "count": len(records),
              "accuracy": float(accuracy_score(labels, predictions)),
              "metrics": classification_report(labels, predictions, labels=classes, output_dict=True, zero_division=0),
              "confusion_matrix": {"labels": classes, "values": confusion_matrix(labels, predictions, labels=classes).tolist()},
              "dataset_hashes": [r[2] for r in records],
              "limitations": ["Separate provenance and representativeness are not verified.",
                              "Exact hashes cannot detect near-duplicates, related groups or leakage.",
                              "Confidence calibration, uncertainty, unknown inputs and distribution shift are not evaluated.",
                              "No release decision or safety claim is made."]}
    output = Path(output).resolve()
    root = Path(dataset).resolve()
    if output == root or root in output.parents:
        raise ValueError("evaluation report must be outside the dataset")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
    return result
