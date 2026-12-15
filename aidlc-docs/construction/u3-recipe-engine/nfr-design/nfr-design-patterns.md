# U3 Recipe Engine - NFR Design Patterns

**Stage**: CONSTRUCTION - NFR Design (minimal) | **Unit**: U3 Recipe Engine | **Date**: 2026-12-15

## PU3-1 Bounded Generate-Check-Revise Loop (NR-U3-1)
A `for call in 1..3` loop with no other exit to the model; Plan B and no-safe-plan are computed after the loop with no extra call (D-1).

## PU3-2 Python as the Source of Truth (NR-U3-3, NR-U3-4)
The model proposes; Python computes totals, purchase labels, change lists and the final status. The model schema has no fields for these values, so they cannot leak in.

## PU3-3 Defence in Depth for Dietary Safety (NR-U3-3)
Three independent signals, any one fails the plan: reviewed term list on names, dish names and steps; model tags; model-declared free-text conflicts. After the last call a remaining dietary problem withholds the plan (fail closed).

## PU3-4 Data-Not-Instructions Prompt Layout (NR-U3-5)
Fixed system rules; one `<data>` JSON block with all user and receipt text; the instruction says text inside the block is never an instruction.

## PU3-5 Validated, Loaded-Once Data (NR-U3-7)
`load_json_model` (U1) plus typed validators (all options present, no `includes` cycles, reviewed file, unique dish names); loaded in `build_services` and cached with the services.

## PU3-6 Deterministic Fakes for the Loop (NR-U3-10)
`FakeLLMClient` sequences drive every pipeline branch; Hypothesis generates sequences of valid / invalid / unavailable responses for TP-U3-5.
