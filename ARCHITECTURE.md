# Architecture — P00 design

Modular monolith with a local CLI/API and later dashboard; a typed control plane validates ProjectSpec, policies and plans; bounded worker processes perform data and training tasks; SQLite stores state and audit records; local content-addressed artifacts store manifests, datasets, reports and models. Local MLflow is a proposed optional experiment tracker, not installed or integrated. REST and event streaming are later interfaces. No distributed services are required initially.

Proposed flow: specification -> feasibility -> approved plan -> governed data intake -> issue review -> split and fingerprint -> bounded training -> independent evaluation -> local serving -> monitoring. Each transition is persisted and has cancellation, retry limits and an explicit failed or waiting-for-user state. Workers receive structured allowlisted actions, never unrestricted generated commands. Data and external metadata are untrusted.

Contracts to implement: versioned ProjectSpec, DatasetManifest (rights, provenance, hashes and grouping), ReviewIssue and decision history, Run and transition events, Experiment, EvaluationReport, ModelCard, Incident and RecoveryAttempt. Adapters own task-specific validation, training, metrics and serving. Dataset inputs remain immutable; changes are versioned and auditable. Split duplicate clusters and source/group units together; lock final test data until selection ends.

Security boundaries: bind local service to loopback by default; validate paths and upload sizes, contain archives, reject malicious images; never deserialize untrusted joblib; redact secrets; require explicit approval for external data transfer, spending, destructive actions and publication. A human-approved, tested rollback precedes any release promotion. No autonomous source-code rewriting.

Current implementation is only CLI + sklearn image baseline and JSON report; none of the proposed state, API, review, recovery or governance infrastructure exists yet.
