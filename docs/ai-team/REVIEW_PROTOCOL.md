# Cross-review protocol

1. Architect publishes immutable task scope, base SHA, permitted paths, assigned writer, reviewer(s), acceptance tests and dependencies. Worker acknowledges task and base. P01 reports only; no source changes.
2. Each reviewer independently reads pinned source and criteria BEFORE reading the author's conclusion. Then compare findings and reproduction evidence. Separate context/session and read-only role where possible; reviewer of own work is forbidden.
3. Reviewer matrix: A01 <- A04+A06+A07; A02 <- A06 (+A04 provenance); A03 <- A02+A06 (+A04 API); A04 <- A01+A06; A05 <- A06 (+A04 API, owner usability); A06 <- A01+A07; A07 <- A04+A06.
4. Severity: Critical = real order/secret exposure, evidence corruption, or catastrophic unsafe action; High = safety, state, data or core execution failure; Medium = bounded noncritical defect; Low = polish/documentation. Critical/High block gate. Missing mandatory evidence also blocks.
5. Report: task_id, role, session_id (actual or UNAVAILABLE), base_sha, reviewed_sha, timestamp UTC, scope, sources, commands/run IDs, expected vs actual, findings severity/location/reproduction/remedy, verdict PASS/FAIL/BLOCKED/UNVERIFIED, next task. No fabricated session IDs or executed tests.
6. Rework: implementer fixes only accepted scope on its branch; reviewer rechecks new SHA. Record disagreement and evidence; architect cannot dismiss a risk veto without resolved evidence and independent re-review.
7. Integration: exact-head CI, independent review, no unresolved mandatory findings, owner approval. Deployment/release separate authorization. Frozen research gates and live lock cannot be bypassed.
8. P01 completion: seven role reports, source citations, cross-review receipts, consolidated architecture options, blockers, verified vs unknown. If independent execution unavailable, label reports single-session and P01 independence gate BLOCKED; do not simulate seven completed reviews.
