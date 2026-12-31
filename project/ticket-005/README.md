# Ticket 005: Declare URIFront proprietary distribution metadata (PLF-44495)

- **ID**: ticket-005
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-31

## Goal and scope

Declare the proprietary Wellmanifest profile selected by the owner in PLF-44495.
Use the LICENSE from PR #8 in both Python distribution formats.
Require a build backend that supports SPDX license expressions and license files.
Keep the module, runtime dependencies and package version unchanged.

## Acceptance criteria

- [x] AC-01: The package declares LicenseRef-Wellmanifest-Proprietary-Anti-Mining.
- [x] AC-02: Both the source distribution and the wheel carry the original LICENSE and consistent metadata.
- [x] AC-03: The installed module imports successfully and the offline tests pass.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 40/100 |
| Complexity | M |
| Estimated effort | 40 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
