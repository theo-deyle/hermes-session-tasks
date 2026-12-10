---
phase: quick-261210-gud
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - plugin/desktop/plugin.js
  - tests/test_desktop_plugin.py
  - .planning/PROJECT.md
autonomous: true
requirements: [quick-261210-gud]

estimate:
  tokens: 40000
  raw_tokens: 40000
  tasks: 2
  confidence: low

must_haves:
  truths:
    - "At each Desktop boot, the Session tasks pane sits as a split at the bottom of the Overview pane group (anchor portal-overview, pos bottom, enforce true), also in a window with a saved layout"
    - "In the Overview dock, the pane asks for a height of 360px, so it does not take half of the column"
    - "When the Overview pane is absent, the pane falls back to the right side with width 320px, minWidth 240px, maxWidth 40rem"
    - "tests/test_desktop_plugin.py asserts the new dock and the full data dict, and the full gate passes"
    - "The public repo main holds the change, the devpc installed pane file equals the repo pane file, origin/main does not change, and the gateway does not restart"
  artifacts:
    - path: plugin/desktop/plugin.js
      provides: "Pane registration with the Overview dock and the 360px height"
      contains: "portal-overview"
    - path: tests/test_desktop_plugin.py
      provides: "Assertions on the new dock in both registration tests"
      contains: "portal-overview"
    - path: .planning/PROJECT.md
      provides: "Default pane position rule and decision row updated to the Overview dock"
      contains: "portal-overview"
  key_links:
    - from: plugin/desktop/plugin.js
      to: tests/test_desktop_plugin.py
      via: "ctx.register contribution data, read by the VM smoke rig"
      pattern: "portal-overview"
    - from: plugin/desktop/plugin.js
      to: ~/.hermes/plugins/hermes-session-tasks/desktop/plugin.js
      via: "git push public main, then hermes plugins update hermes-session-tasks (install ref owner/repo#plugin is a subdirectory fragment of public main)"
      pattern: "portal-overview"
---

<objective>
Dock the Session tasks pane under the Desktop Overview pane, then release the change to the public repo and the devpc install.

Purpose: Theo wants the board in the same right column as the Overview, as a split under it. The Overview has no plugin section slot. The one Overview hook replaces the whole Overview, so the owner chose the bottom dock on the Overview pane group.
Output: a changed pane registration, updated tests, an updated PROJECT.md rule, a push to `public`, and an updated devpc install.

Design source: the existing pane in `plugin/desktop/plugin.js` (S5). No new look. Only the dock position and the dock height change.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@.claude/CLAUDE.md
@plugin/desktop/plugin.js
@tests/test_desktop_plugin.py

Facts the orchestrator verified (do not research again):
- The pane registration is at `plugin/desktop/plugin.js:1362`. Its comment line is at 1361.
- The Desktop Overview pane id is `portal-overview` (`~/.hermes/hermes-agent/apps/desktop/src/store/overview-pane.ts:4`).
- Dock hint type (`apps/desktop/src/components/pane-shell/tree/store.ts:1382`): `{ pane, pos, before?, enforce? }`. Without `enforce: true`, Desktop does not move a pane that sits in a saved layout. With `enforce: true`, Desktop re-homes the pane onto the anchor at each boot. A drag in a session sticks until the next boot. When the anchor is absent, Desktop skips the dock and applies `placement: 'right'`.
- The SDK doc asks for a `height` on a bottom dock (`website/docs/developer-guide/desktop-plugin-sdk.md:330`).
- Release facts found by the planner:
  - The install ref `theo-deyle/hermes-session-tasks#plugin` is a subdirectory fragment, not a branch (`~/.hermes/hermes-agent/hermes_cli/plugins_cmd.py:342-347`). `public` has only `main` and tag `v1.0`. A release is a fast-forward push of `main` to `public`.
  - At planning time, `main` is 57 commits ahead of `public/main` and 0 behind. `git diff public/main..main -- plugin/` is empty, and the devpc installed `desktop/plugin.js` equals the repo file.
  - Phase 7 plan 06 set a rule: the history scan runs again at the final head before every push (`scripts/history_scan.py`, exit 0 means no credential-class hit).
  - `origin` (org repo) takes changes only through a pull request. This plan never pushes to `origin` and opens no pull request.
- The untracked file `.planning/sketches/09-item-states.html` belongs to phase 9. Never stage it.
</context>

<tasks>

<task type="tracer" tdd="true">
  <name>Task 1: Dock the pane under the Overview, end to end through the VM smoke rig</name>
  <files>tests/test_desktop_plugin.py, plugin/desktop/plugin.js, .planning/PROJECT.md</files>
  <behavior>
    - test_plugin_name_and_registration: the full `data` dict equals placement right, dock `{"pane": "portal-overview", "pos": "bottom", "enforce": True}`, width 320px, minWidth 240px, maxWidth 40rem, height 360px.
    - The registration assertions near line 70: dock equals the same dict, and a new assertion checks `data["height"] == "360px"`. Keep the placement, width, minWidth and maxWidth assertions.
  </behavior>
  <action>
    Implements the owner choice: dock the board at the bottom of the Overview pane group.
    1. RED: in `tests/test_desktop_plugin.py`, change the dock assertion near line 70 and the dock entry near line 166 to the new dock dict from the behavior block. Add the height assertion near line 70, and add the `"height": "360px"` entry to the full dict near line 166. Run `uv run pytest -q tests/test_desktop_plugin.py`. It must fail on the dock.
    2. GREEN: in `plugin/desktop/plugin.js` line 1362, replace the current dock object (anchor `workspace`, pos right) with `dock: { pane: 'portal-overview', pos: 'bottom', enforce: true }`. Append `height: '360px'` after `maxWidth: '40rem'`. Keep `placement: 'right'`, width, minWidth and maxWidth for the fallback right placement.
    3. Replace the comment on line 1361 with at most two plain comment lines. Line one: the pane docks under the Overview pane at each boot, and the height keeps it from taking half of the column. Line two: placement, width, minWidth and maxWidth apply when the Overview is absent, and maxWidth keeps the zone from taking the leftover space of the row. Write "the Overview pane" in words. Never name the old anchor in a comment.
    4. In `.planning/PROJECT.md`, change the "Default pane position" bullet near line 100 to: the pane docks as a split at the bottom of the Desktop Overview pane (`portal-overview`), re-homed at each Desktop boot; a drag holds until the next boot; without the Overview it falls back to the right side. Change the decision row near line 130 to the same position, the reason "owner choice 2026-12-10; the Overview has no plugin section slot", and the outcome "✓ Quick 261210-gud".
    5. Run the full gate. Fix any lint, format or type finding in the touched files.
    6. Commit only the three files with an explicit `git add` of each path. Message: `feat(quick-261210-gud): dock the session tasks pane under the Overview`, with the attribution line. Never stage `.planning/sketches/09-item-states.html`.
    No em dash and no en dash in any touched text. Use a spaced hyphen.
  </action>
  <verify>
    <automated>node --check plugin/desktop/plugin.js && uv run pytest -q tests/test_desktop_plugin.py && grep -q "dock: { pane: 'portal-overview', pos: 'bottom', enforce: true }" plugin/desktop/plugin.js && ! grep -q "dock: { pane: 'workspace'" plugin/desktop/plugin.js && grep -q "height: '360px'" plugin/desktop/plugin.js && grep -q '"portal-overview"' tests/test_desktop_plugin.py && bash -o pipefail -c 'uv run ruff check . && uv run ruff format --check . && uv run pyright && uv run pytest -q 2>&1 | tail -15'</automated>
    Gate baselines: new dock literal in plugin.js [HEAD=0 EXPECT>=1]; old workspace dock literal in plugin.js [HEAD=1 EXPECT==0]; height 360px in plugin.js [HEAD=0 EXPECT>=1]; "portal-overview" in tests [HEAD=0 EXPECT>=1].
  </verify>
  <done>Both registration tests assert the Overview dock and the 360px height. The pane registration carries the new data. The full gate passes. PROJECT.md states the new default position. One commit holds the three files, and the phase 9 sketch stays untracked.</done>
</task>

<task type="auto">
  <name>Task 2: Release to the public repo and update the devpc install</name>
  <files>none in the repo (remote `public`, devpc install at ~/.hermes/plugins/hermes-session-tasks)</files>
  <precondition>Task 1 commit is on main, and `git status --porcelain` shows only `?? .planning/sketches/09-item-states.html`.</precondition>
  <action>
    Implements the deploy rule in `.claude/CLAUDE.md`: push to `public`, then `hermes plugins update` on devpc. All commands are bash on devpc.
    1. Record `git rev-parse origin/main` as ORIGIN_BEFORE.
    2. Run `timeout 600 python3 -I scripts/history_scan.py .`. It must exit 0. On exit 1, stop and report the counts only. Never push on a credential-class hit.
    3. Run `timeout 60 git fetch public`, then `git merge-base --is-ancestor public/main main`. It must exit 0 (fast-forward only). Never force-push.
    4. Run `timeout 120 git push public main`. When the auto mode safety check of Claude Code blocks the push, write one non-interactive script to the scratchpad that runs only the push and prints no secret. Return the one `! timeout 120 bash <script>` line, and do every other step yourself.
    5. Check that `git ls-remote public refs/heads/main` returns the SHA of `git rev-parse main`.
    6. Run `timeout 300 hermes plugins update hermes-session-tasks < /dev/null`. Do not restart the gateway: this is a pane-only change, and a restart drops live Desktop connections.
    7. Check that the devpc installed pane file equals the repo file, and that it holds the Overview anchor.
    8. Check that `git rev-parse origin/main` still equals ORIGIN_BEFORE. Never push to `origin`, and open no pull request.
    9. Make one read of the public CI run now: `timeout 30 gh run list -R theo-deyle/hermes-session-tasks --limit 1 --json status,conclusion,headSha`. Record what it shows. Do not wait for the run to finish.
    10. In the summary, record the pushed SHA, the scan result line, the update output line, the CI read, and the human check below.
  </action>
  <verify>
    <automated>R=$(timeout 30 git ls-remote public refs/heads/main) && L=$(git rev-parse main) && test "${R%%[[:space:]]*}" = "$L" && grep -q 'portal-overview' ~/.hermes/plugins/hermes-session-tasks/desktop/plugin.js && cmp plugin/desktop/plugin.js ~/.hermes/plugins/hermes-session-tasks/desktop/plugin.js</automated>
    Gate baselines: exit status of the public main compare [HEAD=1 EXPECT==0]; portal-overview in the installed file [HEAD=0 EXPECT>=1]. The cmp check is a guard: the installed file equals the repo file at HEAD, and it must still equal it after the update.
    <human-check>After the next Desktop start, the Session tasks pane sits as a split under the Overview pane in the right column, about 360px high.</human-check>
  </verify>
  <done>`public/main` equals local `main`. The devpc installed pane file equals the repo file and holds the Overview anchor. `origin/main` is unchanged. The gateway did not restart. The summary records the CI read.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| local repo to public GitHub repo | Every commit on `main` becomes public history |
| public GitHub repo to devpc Hermes install | `hermes plugins update` pulls code from the public repo into the gateway plugin folder |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-Q261210-01 | Information disclosure | `git push public main` (57 phase 8 commits plus this one) | high | mitigate | `scripts/history_scan.py` runs at the final head and must exit 0 before the push (Task 2 step 2) |
| T-Q261210-02 | Tampering | public and org history | medium | mitigate | Fast-forward check before the push, no force-push, no push to `origin`, ORIGIN_BEFORE compare (Task 2 steps 1, 3, 8) |
| T-Q261210-03 | Denial of service | live Desktop connections to the devpc gateway | low | mitigate | Pane-only change: no gateway restart (Task 2 step 6) |
| T-Q261210-SC | Tampering | npm/pip/cargo installs | low | accept | This plan installs no package |
</threat_model>

<verification>
1. `node --check plugin/desktop/plugin.js` passes.
2. `uv run pytest -q tests/test_desktop_plugin.py` passes with the new dock assertions.
3. The full gate passes: `uv run ruff check . && uv run ruff format --check . && uv run pyright && uv run pytest -q`.
4. `public/main` equals local `main`, and the devpc installed pane file equals the repo file.
5. `origin/main` is unchanged.
</verification>

<success_criteria>
- The pane registration docks the board at the bottom of the Overview pane group with `enforce: true` and a 360px height, and keeps the right-side fallback.
- Both registration tests assert the new data, and the full gate passes.
- PROJECT.md states the new default pane position.
- The change is live on `public/main` and in the devpc install, with no gateway restart and no change to `origin`.
</success_criteria>

<output>
Create `.planning/quick/261210-gud-dock-the-session-tasks-pane-under-the-de/261210-gud-SUMMARY.md` when done
</output>
