# Implementation plan and acceptance gates

P00 is an assessment and plan; unknowns below block product acceptance, not the documentation of the assessment. Earlier roadmap numbering governs this repository.

| Phase | Deliverable and minimum evidence for acceptance |
|---|---|
| P00 | Inventory, environment, feasibility, dependency plan, architecture, cost/provider policy, risks and test strategy recorded; unresolved assumptions identified. |
| P01 | Typed configuration, SQLite state, audit logging, local provider registry, budget policy and resource detection; restart and default-deny tests. |
| P02 | Persisted state machine and validated plans; test transitions, cancellation, bounded retries and recovery after restart. |
| P03 | Waste image ingestion, training and prediction end to end on authorized real data; reproducible manifest and measured results, no production claim. |
| P04 | Local and carefully vetted source acquisition with metadata, rights and provenance; refusal on unknown rights, resumability and network-policy tests. |
| P05 | Non-destructive validation, quarantine and review decisions; test malformed input, duplicates and traceable reversals. |
| P06 | Resource-bounded baseline and candidate optimization; compare validation metrics, resource use and reproducibility. |
| P07 | Locked independent target-domain evaluation, per-class metrics, uncertainty, shift and abstention tests against predeclared thresholds; block release if insufficient. |
| P08 | Working local dashboard and API show persisted state, review, results and predictions; end-to-end browser and API tests. |
| P09 | Monitoring and incidents with observable thresholds, privacy controls and simulated incident tests. |
| P10 | Allowlisted bounded recovery and rollback with audit, failure injection and verified recovery; escalation on unsafe actions. |
| P11 | Separate tabular classification and regression adapters with schema, leakage controls and independent metrics. |
| P12 | Threat-model-driven hardening, supported-platform tests, dependency audit and reproducible install. |
| P13 | Full acceptance evidence, model/data cards, known limitations, restore drill and release review; no deployment without approval. |

Progress sequentially, but use the existing slice as a prototype. Do not present a phase as implemented because its plan exists. Baseline acceptance thresholds require a real project specification; they must not be retroactively lowered. Pending: data ownership and licenses, class taxonomy, deployment context and acceptance thresholds. Dependencies, dates and team capacity are estimates until measured.
