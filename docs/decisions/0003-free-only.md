# ADR 0003: Fail closed on cost and external access

Status: accepted as a P00 design constraint; application-wide enforcement remains incomplete.

Context: free credits and keys do not guarantee zero charges, and network access may disclose data. Decision: default to local execution and INR 0 external API expenditure; disable providers until current terms and enforceable zero-cost controls are verified. Require separate authorization for private data transfer or a change of spending policy. Fail closed when cost or permissions are uncertain. No automatic paid fallback. Local electricity, hardware and connectivity are outside the API budget.

Consequences: some operations must pause rather than proceed; provider terms and account settings must be rechecked. This ADR is not evidence that the prototype enforces every network path. See COST_POLICY.md and PROVIDER_MATRIX.md.
