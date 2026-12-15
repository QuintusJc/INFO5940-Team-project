# U4 Follow-Up - NFR Design Patterns

**Stage**: CONSTRUCTION - NFR Design (minimal) | **Unit**: U4 Follow-Up | **Date**: 2026-12-15

## PU4-1 Fixed Routing (NR-U4-1)
A `match` on `FollowUpAction.kind` decides each path; the model never chooses a route for buttons. Chat uses one classification call, and Python decides what follows.

## PU4-2 Reuse the Bounded Pipeline (NR-U4-1, NR-U4-4)
Every recipe change goes through U3 `RecipePipeline.run` (PU3-1 to PU3-3): totals, checks and the 3-call cap apply unchanged.

## PU4-3 Dietary Guard Before the Pipeline (NR-U4-4, Q1)
The restated chat change is matched against the reviewed term list; a conflict is declined in Python with no call. The pipeline checks remain the second line of defence.

## PU4-4 Data-Not-Instructions Chat (NR-U4-3)
The user's message, conversation and plan are only inside the `<data>` block (U3 `_data_block`); the system text forbids revealing or changing rules.

## PU4-5 Keep the Plan on Failure (Q2)
Only results with a plan replace the current plan; failures are shown as notices; the pending request is kept for "Try again".
