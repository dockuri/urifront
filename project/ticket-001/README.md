# Ticket 001: Extract a local URIFront registry and HTML renderer

- **ID**: ticket-001
- **Owner**: agent:codex
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-30

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION covers this implementation and a GitHub pull request for independent review. Publish a standard-library Python module with closed registry validation and offline HTML composition under dockuri. No remote resolver or package release.

## Acceptance criteria

- [x] AC-01: Validate local profiles, reject duplicate data and escape registry text.
- [x] AC-02: Test deterministic rendering, offline constraints and wheel import.
- [ ] AC-03: Verify local governance and submit a pull request for independent approval.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 64/100 |
| Complexity | L |
| Estimated effort | 69 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->

SESSION_EXECUTION_AUTHORIZATION: explicit new-repository seed request; no product implementation before the real baseline.
