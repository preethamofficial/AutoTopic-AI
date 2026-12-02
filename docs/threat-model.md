# Threat model — P00

Scope: trusted local CLI prototype and planned local-first platform. Assets: source data, credentials, model artifacts, project state, compute resources, and financial budget. Actors include a local operator, a malicious dataset/model supplier, a compromised dependency or provider, and an unauthorized network client in future deployments. Trust boundaries are filesystem paths, imported packages, model deserialization, external data/provider requests and a future API/worker boundary.

| Threat | Impact | Required mitigation / present status |
|---|---|---|
| Untrusted joblib | Arbitrary code execution | Load only trusted artifacts; hashes in reports are not signatures. No isolation implemented. |
| Malformed images, oversized files, paths or future archives | Resource exhaustion or filesystem access | Existing image/file checks are partial; bounded worker, safe extraction and path containment need tests. |
| Poisoned, private or unlicensed data | Harmful model, disclosure or rights violation | Provenance and rights review, immutable raw data, quarantine and human review; supplied rights statements are not verification. |
| Leakage and distribution shift | Misleading metrics | Group and near-duplicate isolation, independently sourced holdout, subgroup and shift evaluation; not yet established. |
| External requests or automatic paid fallback | Unapproved cost or disclosure | Default deny; enforce before every network operation, verify hard caps, separately authorize private data transfer; no universal enforcement yet. |
| Compromised dependencies or secrets | Code execution, account compromise | Lock, scan and review packages, least privilege and secret redaction; not yet verified. |
| Unauthorized API access or unsafe autonomous repair | Data loss or service compromise | Loopback default, authentication, allowlisted reversible operations, audit and tested rollback before exposure; future work. |

Residual risk remains high for untrusted inputs or network exposure. No safety-critical autonomous use is authorized by this design.
