# Test strategy

Current evidence: `PYTHONPATH=src python -m unittest discover -s tests -v` passed 2 tests on 2026-12-01, using generated images. This does not demonstrate real waste accuracy, model generalization, security, offline isolation, Linux compatibility or production readiness.

For each change run focused unit tests plus relevant integration tests; test Windows and Linux in CI once added. End-to-end tests must exercise real local files through inspection, training, persisted artifacts and inference. Explicitly verify the network is blocked in OFFLINE_LOCAL, no billable provider is reached in FREE_ONLY, cancellation and restart transitions, database migrations, budget exhaustion and bounded retries. Test traversal, symlinks, oversized and corrupt images, archives and untrusted artifacts. Use temporary directories and assert source files are not mutated.

ML acceptance: freeze a dataset manifest and predeclare thresholds, isolate groups and near-duplicate clusters, use validation for model selection, reserve independently sourced representative test data, and report class counts, macro/weighted F1, per-class recall, confusion matrix, uncertainty and inference resource use. Add calibration, abstention and distribution-shift measurements where supported; state missing measurements. Report seeds and environment. Synthetic fixtures verify mechanics only. Run a reproducibility check and record every failure or blocker, not only passes.

Release requires actual acceptance results and a model/data card, not passing unit tests alone. Controlled recovery requires failure injection and a verified rollback; security tests cannot be skipped to make a release pass.
