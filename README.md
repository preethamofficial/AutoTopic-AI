# AutoTopic AI

A local-first machine-learning project, beginning with an image-classification baseline for labelled waste images. This is an early vertical slice, not a production-ready autonomous platform.

## Setup

Python 3.11+ is required. In a virtual environment, run `pip install -e .`. Dependencies are open source; installation may require internet access. Training and inference make no network calls and incur no API charges. Compute is CPU for this baseline.

Organize your own images as `dataset/class-name/image.jpg`, with at least five unique, valid images per class and at least two classes. Use data you have permission to use. Keep a separate, representative dataset for independent evaluation; the separate evaluation command below can measure it, subject to the limitations described there.

```
autotopic inspect dataset
autotopic train dataset artifacts/run1
autotopic predict artifacts/run1/model.joblib path/to/image.jpg
```

Inspection lists invalid images and exact duplicates without changing source files. Training writes a model and JSON report. The random holdout is a development measurement, not evidence of real-world accuracy. Near-duplicates and related groups can leak across the split. Scores are uncalibrated and the model cannot reject unknown inputs. Do not use it for safety-critical or automated waste-handling decisions. Only load model files you trust: joblib files can execute code when loaded.

See [PROGRESS.md](PROGRESS.md) for implemented scope, verification and outstanding work.

## Project state and dataset manifest

`autotopic resources` shows the current policy and CPU selection. `autotopic project-create state.sqlite --objective "Sort waste" --intended-use "Human review"` creates a local project; use `project-show` and `project-transition` with its ID and current revision to inspect and change its state. These transitions record intent only: they do not start, cancel or resume a job.

`autotopic manifest dataset manifest.json --source "local collection" --rights "owner permission"` records file hashes, labels, inspection issues and a user-supplied rights statement. The statement is not independently verified. Store the manifest outside the dataset. Training output must also be outside the dataset, and an existing model/report is not overwritten.

Only OFFLINE_LOCAL and FREE_ONLY policy values are modeled; no network provider is implemented. The policy is not yet wired into a worker or complete application-wide enforcement mechanism.

## Separate evaluation

After training with this version, supply a separately collected labelled dataset with exactly the same class names:

```
autotopic evaluate artifacts/run1/model.joblib artifacts/run1/report.json independent-data artifacts/evaluation.json
```

The command checks that the model matches the training report, rejects identical file hashes found anywhere in the original dataset, rejects inspection issues and refuses to overwrite an existing report. It reports accuracy, per-class metrics and a confusion matrix. A matching hash does not make an untrusted model safe: only load trusted model and report files. A separate folder and an absence of exact matches do not prove independent collection, representative coverage, or absence of near-duplicates. Reports include data hashes and should be handled as potentially sensitive metadata. No release decision or real-world accuracy is implied.

## P00 environment check

From the repository root, `python scripts/check_environment.py` checks the Python version, declared direct dependency versions and free disk without making network calls. It does not install packages, verify GPU capability, check vulnerabilities or prove a reproducible environment. For tests without installing the package, set `PYTHONPATH` to `src` (PowerShell: `$env:PYTHONPATH="src"`) and run `python -m unittest discover -s tests -v`. See [P00 verification](docs/progress/p00-verification.md) and [threat model](docs/threat-model.md).

The P01 local provider registry only permits the built-in local provider; unrecognized providers are denied. This is an application-level check, not a network firewall or guarantee about dependencies. The current baseline selects CPU and does not detect GPUs. See PROGRESS.md for remaining P01 work.

Training refuses exact duplicate images assigned to different classes. Resolve those label conflicts before training; source images are not changed by inspection.

## Local review and curated snapshots

Inspect first with `autotopic inspect DATASET`. Issue indexes are zero-based in the returned issues list. Record a decision with `autotopic review-decide DATASET STATE.sqlite PROJECT_ID INDEX quarantine --rationale "reason"`; inspect again before deciding because indexes can change. `autotopic review-history STATE.sqlite PROJECT_ID` lists decisions. `autotopic curate DATASET NEW_DIRECTORY STATE.sqlite PROJECT_ID --source "local collection" --rights "owner permission"` copies validated unique images to a new directory and writes a sibling manifest. Original files are preserved; existing output is refused. Invalid and duplicate images are excluded even if a review says retain. Decisions are bound to a path, source directory and content hash; changed content requires a new review. Rights statements are not independently verified.

`autotopic review-sample DATASET STATE.sqlite PROJECT_ID RELATIVE_PATH quarantine --rationale "reason"` records a decision on a usable sample. Curated snapshots omit quarantined and reopened samples; an explicit retain decision permits inclusion again. Decisions apply to the inspected file hash and do not alter source files.

## Local model comparison

Run `autotopic optimize DATASET NEW_OUTPUT_DIRECTORY` to compare a logistic regression baseline with a bounded random forest using one stratified development split. The selected model, candidate metrics, timing, split hashes and limitations are saved locally. `--max-files` sets a limit up to 2,000; fitting uses one thread and a fixed candidate set. This does not impose a hard memory or time limit. The development split is used for selection, not independent evaluation. Only load trusted joblib models. Evaluate on separate authorized, representative data before considering deployment.

## Evaluation thresholds

Prepare criteria before evaluation, for example `{"min_macro_f1":0.75,"min_recall":0.60,"min_support":20,"classes":["glass","paper"]}`; choose values for the actual use, not from this example. Run `autotopic assess EVALUATION.json CRITERIA.json OUTPUT.json` to check macro-F1, each class recall and minimum support. It returns a failing exit status when thresholds are not met. Passing is not release approval, and this command cannot establish when criteria were chosen or verify independent data provenance, subgroup coverage, calibration or safety.

## Durable local inspection jobs

Create a project in DRAFT, then run `autotopic plan-create STATE.sqlite PROJECT_ID --max-attempts 2` and `autotopic job-create STATE.sqlite PROJECT_ID DATASET`. The latter returns a job ID. Run it with `autotopic job-run STATE.sqlite JOB_ID`; inspect its persisted status and result with `job-show`. A failed attempt returns a nonzero status and can be run again while it remains queued. An expired five-minute lease can be reclaimed by another explicit run, with a limit of three attempts. `job-cancel` prevents a late result from being accepted, but does not interrupt an inspection already running. Only read-only inspection is executable through this job system; multi-step plans and write operations are not supported. A long inspection may overlap a reclaimed read-only attempt; lease tokens prevent an older attempt from replacing the newer result.

If inspection finds identical images with different class labels, curation stops until the duplicate is explicitly quarantined through `review-decide`. This records the human decision to keep the first-seen class; choosing another class requires correcting the source or preparing a separate dataset. Reopening the issue blocks curation again. Source files are not changed.

## Group-aware development splits

Training and optimization accept an optional `--groups groups.csv`. The CSV must have exactly `path,group` headers and one row for every usable image, with paths relative to the dataset root using forward slashes. Give images of the same object, person, capture session or other related source the same group. The split keeps declared groups together and requires at least five groups per class; it fails if it cannot put every class in both partitions. Without this option, the existing random split is used. This does not detect missing relationships or establish independent evaluation; prepare group labels before model selection.

## Local dashboard

Install the project in a virtual environment, then run `autotopic dashboard STATE.sqlite`. Open `http://127.0.0.1:8787` on the same computer. The dashboard creates local image projects and inspection plans, queues and runs inspections, and displays summaries and up to 30 issues. For all issues use the CLI. The service binds to loopback and is intended for a trusted single-user machine; it has no user authentication and is not designed for public or multi-user hosting. Dataset paths must be accessible to the local process. Training, detailed review, prediction, model evaluation and deployment are not yet available in the dashboard. Install test dependencies with `pip install -e ".[test]"` to run the tests.

## Inspection incidents

Use `autotopic monitor-scan STATE.sqlite` to detect failed inspection jobs and expired inspection leases, then `autotopic incident-list STATE.sqlite --status OPEN` to see recorded incidents. The local dashboard provides a “Check incidents” button and lists open incidents. Scans are user-triggered; there is no background monitoring or notification. An expired lease does not prove a worker has stopped. Incidents resolve on a later scan when the recorded condition clears. This is not model drift monitoring or automated repair.

## Recovery of expired inspections

After a scan detects an expired inspection lease, use `autotopic recover-inspection STATE.sqlite INCIDENT_ID` or the dashboard’s retry button. The retry is restricted to read-only inspections and respects the original attempt limit; `autotopic recovery-list STATE.sqlite` shows recorded attempts. A previous worker may still be reading when its lease expires. Tokens prevent a superseded worker from publishing its result, but do not stop the process. No automated source changes, model deployment or rollback are performed.

## Tabular CSV baselines

`autotopic tabular-train DATA.csv NEW_RUN_DIRECTORY --target COLUMN --task classification` trains a local classifier; use `--task regression` for a numeric target. CSVs must have unique headers, at least 10 rows, at most 100 columns, 10,000 rows and 10 MiB. Numeric and categorical features are inferred from the development training partition, with missing numeric values imputed; high-cardinality categorical columns are limited. Exact stripped-text feature rows are grouped during the development split. Numeric formatting differences and related rows can still leak.

Use `autotopic tabular-evaluate NEW_RUN_DIRECTORY/model.joblib HELD_OUT.csv NEW_REPORT.json` for a separately supplied CSV with matching feature columns and target. The command rejects exact stripped-text feature overlap, but cannot establish independently collected data or catch all near duplicates. `autotopic tabular-predict MODEL --row-json '{"feature":"value"}'` predicts one row; shell quoting varies by platform. Model files use joblib and can execute code: load only trusted artifacts. Reports and model bundles include feature hashes and may contain sensitive metadata. Choose data rights and success thresholds for the intended use before evaluation.
