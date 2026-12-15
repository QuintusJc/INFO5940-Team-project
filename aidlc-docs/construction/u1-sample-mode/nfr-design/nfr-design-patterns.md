# U1 Could Slot (Sample Mode) - NFR Design Patterns

**Stage**: CONSTRUCTION - NFR Design (minimal) | **Date**: 2026-12-15

- **PS-1 Swap the client, keep the code path** (NR-S-1, NR-S-3): only the `LLMClient` changes; every check runs as in real use.
- **PS-2 Validate at call time** (NR-S-2, layer rule): infra stores raw JSON and validates into the schema type it is given.
- **PS-3 Fail closed**: anything not recorded is `unavailable("sample_mode")`, never an invented answer.
