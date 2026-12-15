# U5 Planner - NFR Design Patterns

**Stage**: CONSTRUCTION - NFR Design (minimal) | **Unit**: U5 Planner | **Date**: 2026-12-15

## PU5-1 Derived, Never Stored (NR-U5-2)
The shopping list is a pure function of the current plan, the confirmed list and the marks; only the marks are stored.

## PU5-2 Handoff Without a Call (NR-U5-1)
`from_generator` copies frozen models; no client is touched.

## PU5-3 One Slot Interface for Two Pages (NR-U5-7)
`PlanSlot` wraps the session keys of each page so the plan view and the follow-up section are written once.

## PU5-4 Exact Arithmetic (TP-U5-1)
Amounts are `Fraction`s until display, so sums are exact and order-independent.
