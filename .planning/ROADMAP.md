# Roadmap: hermes-session-tasks

## Milestones

- [x] **v1.0 Session task board** - 7 phases, 62 plans, shipped 2026-11-26. Details: `.planning/milestones/v1.0-ROADMAP.md`.
- [ ] **v1.1 Task states and shared tasks** - phases 8 to 10, started 2026-11-26.

## Phases

- [ ] **Phase 8: Test setup for the newer Hermes** - The checks on devpc run against the installed Hermes again.
- [ ] **Phase 9: Item states** - An item carries a state from a configurable set, with a date for the scheduled state.
- [ ] **Phase 10: Master list and shared items** - One list shows all session items, and one item can live on several boards.

## Phase Details

### Phase 8: Test setup for the newer Hermes
**Goal**: Every check that names the real Hermes finds it from the installed Hermes, so each later change is tested against the real Hermes on devpc.
**Depends on**: Nothing
**Requirements**: ENV-01, ENV-02, ENV-03
**Success Criteria** (what must be TRUE):
  1. `./scripts/check.sh` prints `check: all ok` on devpc.
  2. `uv run pytest -q -rs -m hermes` runs with 0 skipped and 0 failed on devpc.
  3. No file under `tests/` or `scripts/` names `~/.hermes/hermes-agent/venv`.
  4. The session reader contract test passes on the storage interface path, and on the `SessionDB` path when the installed Hermes still has it.
**Plans**: TBD

### Phase 9: Item states
**Goal**: Theo and the agent can give an item a state that says why it is open, and Theo can configure the set of states.
**Depends on**: Phase 8
**Requirements**: STAT-01 to STAT-09
**Success Criteria** (what must be TRUE):
  1. In the pane, Theo sets an item to blocked, scheduled with a date, cancelled or in progress in another session, and the checkbox shows a different mark for each state.
  2. Theo changes the set of states, and the pane and the agent use the new set.
  3. The agent reads and sets states through `board_read` and `board_edit`.
  4. A board made with v1.0 opens with every item in the right state, and a markdown export followed by an import keeps each state.
**Plans**: TBD
**UI hint**: yes - sketches under `.planning/sketches/` before the decisions.

### Phase 10: Master list and shared items
**Goal**: Theo sees the items of all sessions in one list, and can take an item into another session, where a change shows on every board that holds it.
**Depends on**: Phase 9
**Requirements**: SHAR-01 to SHAR-08
**Success Criteria** (what must be TRUE):
  1. The pane shows a master list of all session items, grouped by session.
  2. Theo copies the id of an item, quotes it in another session, and the item shows on that board, marked as shared with the name of its home session.
  3. Theo checks off the shared item in one session, and it shows as done in the other session with no reload.
  4. Theo removes the shared item from one board, and it stays on the other. A deleted session does not delete an item that another board holds.
**Plans**: TBD
**UI hint**: yes - sketches under `.planning/sketches/` before the decisions.

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 8. Test setup for the newer Hermes | 0/0 | Not started | - |
| 9. Item states | 0/0 | Not started | - |
| 10. Master list and shared items | 0/0 | Not started | - |
