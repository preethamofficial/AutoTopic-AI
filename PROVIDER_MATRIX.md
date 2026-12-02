# Provider matrix

Reviewed 2026-12-01 using official documentation. This is a planning review, not proof of account eligibility, integration, licensing, availability or spending protection. Recheck before use.

| Provider / tool | Classification and initial decision | Evidence / caveat |
|---|---|---|
| Local filesystem, scikit-learn, Pillow | Local baseline only, no external inference fee | No dataset rights are conferred. Installed packages still require supply-chain review. |
| PyTorch | Candidate local CPU/GPU runtime, not integrated | [Official local setup](https://docs.pytorch.org/get-started/locally/); hardware and build determine acceleration. |
| Ollama | Executable present locally; candidate only, not integrated or tested | Local executable availability does not establish model availability, offline behavior or cost; verify configuration before enabling. |
| Hugging Face Hub datasets | Future opt-in data discovery only | [Dataset cards](https://huggingface.co/docs/hub/main/datasets-cards); inspect each dataset's license, privacy, access conditions and attribution. Network transfer requires authorization where private data is involved. |
| UCI datasets | Future candidate, not integrated | Verify each dataset's specific license and terms before use; no universal usage grant is assumed. |
| Hugging Face Inference Providers | Disabled in FREE_ONLY | [Pricing](https://huggingface.co/docs/inference-providers/en/pricing) describes limited credits and pay-as-you-go; account-specific controls cannot be assumed. |
| Paid cloud inference / GPU / hosting | Disabled | No integration or billing guarantee verified. Explicit authorization and a separately enforceable budget are prerequisites. |
| MLflow | Proposed local experiment tracking, not integrated | [Self-hosting](https://mlflow.org/docs/latest/self-hosting/) supports local SQLite; secure any server and restrict network exposure. |

No provider is enabled solely because a key exists. Verify pricing, authentication, quotas, rate limits, privacy, commercial permissions, data residency, model licensing and automatic billing against official current terms before integration. No public hosting or private-data transmission is authorized by this matrix.

GitHub Actions: [official billing documentation](https://docs.github.com/en/billing/concepts/product-billing/github-actions) states standard hosted runners are free for public repositories; private usage and other services can incur charges. Repository/account status, limits and billing are not verified; no workflow is enabled by this assessment.
