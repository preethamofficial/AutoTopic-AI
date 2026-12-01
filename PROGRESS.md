# Progress

## Initial vertical slice

Implemented: offline local image inspection, exact-byte duplicate exclusion, feature extraction, stratified holdout, CPU baseline training, classification report and prediction CLI. No hosted providers or paid calls are implemented. Source data is not modified.

This baseline is deliberately limited: it does not acquire datasets, review labels, detect near duplicates, use a GPU or pretrained network, calibrate confidence, reject unknown inputs, or provide independent evaluation. The holdout is not suitable for a release claim. No real waste dataset has been supplied, so no real-world accuracy claim is made.

## Remaining roadmap

P00: assessment and planning documents completed; project-specific data, acceptance criteria and deployment requirements remain open. See docs/progress/p00-assessment.md. P01–P02: durable state, policies, specifications and orchestration. P03: validate the waste slice on licensed representative data. P04–P05: governed acquisition, provenance, safe quarantine and human review. P06–P07: bounded optimization, leakage-resistant splits and independent evaluation. P08–P10: dashboard, monitoring and controlled recovery. P11–P13: tabular adapters, security hardening and acceptance testing. All remain incomplete unless explicitly evidenced here.

## Increment: local control and provenance

Added a default-deny local operation policy, CPU resource selection, SQLite project specifications and audited revision-checked state transitions, plus non-destructive local dataset manifests with a required user-supplied rights statement. Output paths cannot be inside source data, and model/report files are not overwritten. On 2026-12-01 five unittest cases passed on Windows and synthetic data. A first test run found an open SQLite connection on Windows; explicit connection closure fixed it and the suite passed on rerun.

P01 and P02 are partial: no integrated worker, execution, restart recovery, cancellation of running jobs, structured logging, full typed configuration, automatic GPU selection or universal policy enforcement. P04/P05 are partial: rights are not verified, no download connectors, perceptual deduplication, quarantine or interactive review exist. P03 still lacks representative waste data and measured real-world results. P06–P13 remain incomplete, including independent evaluation, dashboard, monitoring, recovery, tabular tasks and release acceptance. State transitions alone do not run jobs. No phase is accepted merely by this increment.
