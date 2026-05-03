# Architecture — Seed Crystal Input Processing Layer

## Genesis

This service was generated from a single keynote-grade visual: the
**Input Processing Layer** seed crystal. The proprietor declared this
image the *root* of the integrated Master Grid platform on 2026-05-02.
Every architectural decision below is anchored in that visual.

## Visual → Code translation

| Image element | Code embodiment |
|---|---|
| ~50 translucent prismatic columns | `Channel` enum + `router.py` `_REGISTRY` (extensible per-channel handlers) |
| Variable column heights | Per-channel handlers of variable depth — some do single inspection, others run multi-step pipelines |
| Hexagonal cluster topology | The 7-layer Master Grid contract forms the cluster's coordination geometry |
| Central warm-amber glow | `dispatcher.py` — `Dispatcher.dispatch()` traverses all 7 layers in canonical order |
| Crystalline lattice base | `audit.py` — append-only immutable substrate; every layer crossing leaves an entry |
| Translucent material | The "observability promise" — no hidden state; every step queryable via `/input/audit` and `/input/lifecycle/{id}` |

## Runtime architecture

```
                         ┌──────────────────────────────────┐
        HTTP request ──▶ │  FastAPI app (seed_crystal/app)  │
                         └──────────────┬───────────────────┘
                                        │
                                        ▼
                         ┌──────────────────────────────────┐
                         │  Dispatcher (the golden glow)    │
                         │  drives Master Grid L1 → L7      │
                         └──────────────┬───────────────────┘
                                        │
        ┌───────────────┬───────────────┼───────────────┬───────────────┐
        ▼               ▼               ▼               ▼               ▼
┌──────────────┐┌──────────────┐┌──────────────┐┌──────────────┐┌──────────────┐
│ L1 Baseline  ││ L2 Coord     ││ L3 Fact Work ││ L4 Design    ││ L5 Integrate │
│ doc_id +     ││ done state   ││ inspect      ││ route to     ││ hand off to  │
│ create lc    ││ defined      ││ event facts  ││ channel hdlr ││ downstream   │
└──────────────┘└──────────────┘└──────────────┘└──────────────┘└──────────────┘
                                                                        │
                                                       ┌────────────────┤
                                                       ▼                ▼
                                            ┌──────────────┐  ┌──────────────┐
                                            │ L6 Govern    │  │ L7 Response  │
                                            │ pii / size / │  │ envelope     │
                                            │ load checks  │  │ + lc=ACK     │
                                            └──────┬───────┘  └──────┬───────┘
                                                   │                 │
                                                   ▼                 ▼
                                       ┌─────────────────────────────────┐
                                       │  audit.LOG  (immutable substrate)│
                                       └─────────────────────────────────┘
```

## Module map

| Module | Master Grid layer(s) | Responsibility |
|---|---|---|
| `app.py` | (HTTP boundary) | FastAPI app — routes, OpenAPI, Swagger UI |
| `master_grid.py` | (contract) | 7-layer enum + `@contract` decorator + introspection |
| `models.py` | L1, L7 | Pydantic `InputEvent` + `OutcomeEnvelope` + NLCA 10-field schema |
| `lifecycle.py` | L2 | RECEIVED → CLASSIFIED → DISPATCHED → ACK FSM |
| `router.py` | L4 | Channel → handler registry (the columns) |
| `dispatcher.py` | L1–L7 | Drives full pipeline (the golden glow) |
| `audit.py` | L6 | Append-only immutable log (the substrate) |
| `parsers/glyph.py` | L3, L4 | Embedded Glyphic Codex DSL parser (227 lines, EBNF) |
| `parsers/glyph_codex.py` | L4 | GLYPH_TO_FUNCTION map (40 entries) |

## Integration directives honored

| Companion project | Integration mechanism |
|---|---|
| **Glyphic Codex DSL** (canon #16) | `parsers/glyph.py` is the byte-equivalent extract from that repo |
| **AI_Memory_Core** (canon #7) | `glyph_dsl.py` lineage flows from AMC → Glyphic Codex → here |
| **Neural Lattice (NLCA)** (canon #10) | `models.py` Zone/Status/ArtifactType + `doc_id` regex match NLCA exactly |
| **7 Layer Architecture Template Pack** (canon #11) | Master Grid 7-layer contract is the runtime instantiation |
| **iOS Compliance Framework** (canon #14) | L6 Governance hook is the integration point for iOS validators |
| **SDLC Framework** (canon #13) | Audit log is structured for SDLC traceability matrix consumption |
| **Hub and Spoke AI Chatbot** (canon #15) | Seed Crystal IS the hub; downstream services become spokes |

## Test strategy

| Test file | Covers |
|---|---|
| `test_master_grid.py` | Layer enum, decorator, contract introspection |
| `test_lifecycle.py` | FSM transitions (forward, reverse-blocked, skip-blocked, terminal) |
| `test_dispatcher.py` | Async pipeline, all 7 layers traversed, governance flags fire |
| `test_glyph_parser.py` | EBNF parser smoke + edge cases |
| `test_app.py` | End-to-end FastAPI TestClient — every endpoint, parse-error path, lifecycle inspection |

## What's intentionally NOT in v0.1.0

- **Persistent SQLite** — audit and lifecycle live in process memory; persistence layer is a planned v0.2.0 module
- **Frontend** — the GUI/dashboard from the integrated platform topology is the responsibility of the future `frontend/` sibling repo
- **Authentication** — the platform-level auth layer is planned for the L6 Governance expansion
- **Downstream integration HTTP calls** — the dispatcher currently *records* downstream handoff to the audit log; actual HTTP POST to NLCA `/api/documents` is a v0.2.0 plug-in

## Versioning

- v0.1.0 — this release. Boot-verifiable. All 7 Master Grid layers traversable. Glyph DSL native intake working.
- v0.2.0 (planned) — SQLite persistence, real downstream HTTP integration, auth middleware
- v0.3.0 (planned) — frontend dashboard (React 18 + TS, matching EARP stack)

## License

MIT — see `LICENSE`.
