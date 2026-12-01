# Progress

## Initial vertical slice

Implemented: offline local image inspection, exact-byte duplicate exclusion, feature extraction, stratified holdout, CPU baseline training, classification report and prediction CLI. No hosted providers or paid calls are implemented. Source data is not modified.

This baseline is deliberately limited: it does not acquire datasets, review labels, detect near duplicates, use a GPU or pretrained network, calibrate confidence, reject unknown inputs, or provide independent evaluation. The holdout is not suitable for a release claim. No real waste dataset has been supplied, so no real-world accuracy claim is made.

## Remaining roadmap

P00: assessment and planning documents completed; project-specific data, acceptance criteria and deployment requirements remain open. See docs/progress/p00-assessment.md. P01–P02: durable state, policies, specifications and orchestration. P03: validate the waste slice on licensed representative data. P04–P05: governed acquisition, provenance, safe quarantine and human review. P06–P07: bounded optimization, leakage-resistant splits and independent evaluation. P08–P10: dashboard, monitoring and controlled recovery. P11–P13: tabular adapters, security hardening and acceptance testing. All remain incomplete unless explicitly evidenced here.
