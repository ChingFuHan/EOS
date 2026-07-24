# EOS — Evolution Operating System (MVP)

Controlled multi-model evolution experiment platform. See the Implementation Baseline
`EOS_MVP_Engineering_Plan_v2.md` and `docs/` for requirements, decisions, and the gap analysis.

- **Baseline**: `EOS_MVP_Engineering_Plan_v2.md`
- **Requirements**: `docs/requirements.md` (stable `REQ-*` IDs)
- **Decisions**: `docs/decisions.md`
- **Progress**: `docs/gap_analysis.md`, `reports/tasks/`

## Runtime
Canonical orchestrator runtime is CPython **3.11+** (DEC-003-1). The sandbox container Python
(candidate execution) is fixed separately in EOS-008.

## Development
```bash
python -m pytest        # run the test suite
```

Status: implementation in progress, one Task Card at a time (EOS-001 … EOS-012).
The MVP is **not** complete until EOS-012 (vertical slice) passes; no benchmark claims until Phase 9.
