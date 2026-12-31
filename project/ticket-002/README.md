# Ticket 002: Read, choose, change and cancel booking offers

- **ID**: ticket-002
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-31

## Goal and scope

Booking Bridge FBB-06 (Planfile PLF-44419, issue #4). `OfferDialog` presents one to three
offers with the full price, records a choice after a separate yes, and takes requests for
other windows or for a cancellation. Fictitious data only.

## Acceptance criteria

- [x] AC-01: Two offers are read out with an explicit price and a choice needs a confirmation. An unknown price, an expired offer and an unclear answer never lead to a choice.

## Not done

- No slot is held and nothing is paid, sent or cancelled. `selection()` is input for an executor such as the Fabless reservation simulator; the two are not connected yet.
- No trial with people, a phone line or a screen reader.
- The text of new windows is passed on as written. The Fabless intake reads the dates.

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
| Estimated effort | 43 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
