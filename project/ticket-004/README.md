# Ticket 004: Apply Wellmanifest license for public Python distribution (PLF-44495)

- **ID**: ticket-004
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-31

## Goal and scope

Apply the proprietary profile explicitly selected by the owner for URIFront in PLF-44495.
Use the Wellmanifest license selector with the explicit proprietary option.
The integration ticket will add the matching Python distribution metadata.
Repository visibility and published packages are outside this change.

## Acceptance criteria

- [x] AC-01: The owner chose the Wellmanifest proprietary profile for URIFront.
- [x] AC-02: LICENSE matches the proprietary template in wellmanifest/license at e430975f093a48c3bfb155a7bbdc34fe5164372d byte for byte.
- [x] AC-03: The offline tests pass with no change to the Python module.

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
