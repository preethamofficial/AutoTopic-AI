# Project specification — P00

Status: planning baseline, 2026-12-01. The existing code is an early image-classification experiment, not the platform described below.

## Objective and users
Enable small teams to turn a documented business problem and authorized data into an evaluated local ML solution. Initial demonstration: classify labelled waste images for human-assisted sorting. Later task families: tabular classification and regression. Unsupported or ambiguous problems must stop with questions, not fabricate results. Intended users, actual waste categories, operating environment, error costs and numerical success thresholds remain to be supplied for each project.

## Defaults and constraints
FREE_ONLY, INR 0 external expenditure, local-first and AUTO compute are design requirements. The existing baseline runs CPU only and has no provider policy engine; AUTO is not yet implemented. No private data transmission, paid operation, billing activation or public deployment without explicit authorization. Offline local execution should work with previously installed dependencies and locally available data/models. No safety-critical autonomous decision claims.

## Feasibility
Conditionally feasible for a local image baseline: Python and image/ML dependencies are available on the inspected machine. Representative, licensed labelled waste data and a separate target-domain test set are not available in this repository. Meaningful accuracy, robustness, release eligibility and compute duration cannot yet be established. The first model's random holdout is development evidence only, not independent evaluation. GPU capability and performance on other systems must be detected at runtime.

## Questions before model acceptance
Which materials and label definitions? Who makes decisions and what happens on errors? What target population, lighting, collection sites and dates? What data rights and retention rules apply? What independent data and baseline are available? What minimum per-class recall, macro-F1, abstention and latency are required? Establish thresholds before model selection and preserve the independent test set.
