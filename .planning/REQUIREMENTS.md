# Requirements: hermes-session-tasks v1.1

**Milestone:** v1.1 Task states and shared tasks
**Defined:** 2026-11-26
**Core value:** Items the agent lists for Theo and the agent's own steps stay visible and editable in the pane for the whole session.

## v1.1 Requirements

### Test setup (ENV)

- [x] **ENV-01**: The pin check and every test that runs against the real Hermes find the Hermes Python and its packages from the installed Hermes, with no fixed venv path.
- [x] **ENV-02**: `./scripts/check.sh` prints `check: all ok` on devpc with the Hermes that is installed there.
- [x] **ENV-03**: The contract test of the session reader runs against the real Hermes on both paths: the storage interface and the old `SessionDB`.

### Item states (STAT)

- [ ] **STAT-01**: An item has one state from a set. The default set holds: open, done, blocked, scheduled, cancelled, in progress in another session.
- [ ] **STAT-02**: Each state has a checkbox mark, a label and a flag that says whether it counts as done.
- [ ] **STAT-03**: Theo can change the state of an item in the pane.
- [ ] **STAT-04**: A scheduled item holds a date, and the pane shows it.
- [ ] **STAT-05**: Theo can configure the set: add, rename, remove and reorder states, and set the order the checkbox steps through.
- [ ] **STAT-06**: The agent reads the state of each item and can set it with `board_edit`.
- [ ] **STAT-07**: The markdown export and import keep the state of each item.
- [ ] **STAT-08**: A board of v1.0 opens with no loss: open stays open, checked becomes done.
- [ ] **STAT-09**: The open count of a board counts every state that does not count as done.

### Master list and shared items (SHAR)

- [ ] **SHAR-01**: The pane shows a master list with the items of all sessions, grouped by session.
- [ ] **SHAR-02**: Each item has an id that is unique across all boards, and Theo can copy it from the pane.
- [ ] **SHAR-03**: When Theo quotes that id in another session, the agent adds the item to the board of that session.
- [ ] **SHAR-04**: A shared item is one record. A change of its text or state in one session shows in every session that holds it.
- [ ] **SHAR-05**: The pane marks a shared item and names the other sessions that hold it.
- [ ] **SHAR-06**: Theo can remove a shared item from one board, and it stays on the other boards.
- [ ] **SHAR-07**: The agent sees which items of its board are shared, and from which session each one comes.
- [ ] **SHAR-08**: When a session is deleted, its shared items stay on the other boards that hold them.

## Future Requirements

- Reorder of items in the pane and in the agent tools (BORD-01 of v1.0).

## Out of Scope

| Item | Reason |
|------|--------|
| A project board with items that belong to no session | The master list is a view of session items |
| Priorities and assignees | Not needed for a remember list |
| Sync to Super Productivity or GitHub | Copy as markdown covers export |
| Reading, writing or wrapping `todo_list` | Project boundary |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| ENV-01 | 8 | Complete |
| ENV-02 | 8 | Complete |
| ENV-03 | 8 | Complete |
| STAT-01 | 9 | Pending |
| STAT-02 | 9 | Pending |
| STAT-03 | 9 | Pending |
| STAT-04 | 9 | Pending |
| STAT-05 | 9 | Pending |
| STAT-06 | 9 | Pending |
| STAT-07 | 9 | Pending |
| STAT-08 | 9 | Pending |
| STAT-09 | 9 | Pending |
| SHAR-01 | 10 | Pending |
| SHAR-02 | 10 | Pending |
| SHAR-03 | 10 | Pending |
| SHAR-04 | 10 | Pending |
| SHAR-05 | 10 | Pending |
| SHAR-06 | 10 | Pending |
| SHAR-07 | 10 | Pending |
| SHAR-08 | 10 | Pending |

- v1.1 requirements: 20 total
- Mapped to phases: 20
- Unmapped: 0
