# Master plan V1.0 — proposed, dependency gated

P00 Governance: role prompts, rules, review, queue, handoff and capability check. Docs ready after verified commit; independent-worker pilot and owner acceptance remain open.
P01 Read-only EBA/BYBE audit: all roles report on pinned sources, cross-review. Include PR #150 (do not duplicate). Diagnose production failures without changing production. Inventory existing research locks, licensing, local Windows feasibility.
P02 Architecture decision: use EBA base, compare independently implemented BYBE adapter versus compatible reuse. Freeze interfaces/data and authority boundaries; decide local Windows vs Linode without silently replacing canonical deployment. Owner accepts design after review.
P03 Restore/verify runtime: exact-head tests and read-only production diagnosis; authorized repairs only; persistent paper restart evidence.
P04 Market data: public market-data ingestion, venue alignment, freshness/gaps, historical provenance. Preserve frozen datasets.
P05 AI advisory: strict schema, cache, bounded calls, no new costs, offline mocks, explicit authorization for any real API test. NO_TRADE on invalid.
P06 Quant: independent research campaign only after scientific authority; preserve next-D0 and zero survivors; do not require profitable strategy to declare software plumbing operational.
P07 Paper and risk: deterministic controls, fees/slippage, accounting, restart/replay/invalid input; execute a real simulated fill in test, not real order.
P08 UI: finish localization and five-tab simplicity, accessible research, actual mobile tests; PR #150 tracked separately and reconciled only with approval.
P09 System E2E: startup -> public data -> analysis -> risk -> simulated fill -> ledger -> restart -> stop entries; failure path tests; no profit claims.
P10 Packaging: Windows clean machine offline module inclusion, source/hash manifest, verified update/rollback; PWA compatible. No publish without owner release gate.
P11 Soak and handoff: resource/latency/error monitoring and reproducible evidence; no new paid service or live unlock.

Software acceptance and profitability are separate axes. Progress is evidence of completed gates, not estimated percentages. Parallelize read-only audits first; do not parallel-write same paths. Every phase needs explicit task scopes, exact SHA review, relevant tests and no unresolved Critical/High.
