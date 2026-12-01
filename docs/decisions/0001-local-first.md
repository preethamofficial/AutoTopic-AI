# ADR 0001: local-first modular monolith

Status: proposed, 2026-12-01. Choose a Python modular monolith with local files and SQLite first, isolated workers for heavy tasks, and task-specific adapters. This reduces operational requirements and supports zero external API expenditure. SQLite limits concurrent write throughput and isolated workers need explicit resource boundaries; revisit after measured demand. MLflow is an optional later integration, not a prerequisite to running the present baseline. No cloud provider is enabled by this decision.
